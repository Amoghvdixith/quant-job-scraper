"""Cross-run duplicate removal: every listing that was ever in an email or Excel file is
remembered in data/seen_listings.json, and a later run only shows listings that aren't in it.

Two listings are the same when they share:
  * a normalised link (tracking parameters, "www.", country subdomains and trailing slashes
    removed; LinkedIn links reduced to the job number), or
  * a listing ID (LinkedIn job number, Indeed jk, eFinancialCareers id, Greenhouse/Lever/
    Workday/SmartRecruiters/Ashby/Oracle job ids, NHS and Civil Service job references), or
  * the same title, company and location, or
  * near enough the same title (case, punctuation, word order, abbreviations, "(m/f/d)" tags,
    a trailing location) at the same company and location, with the same seniority and
    employment type. The platform and the posting date don't matter, so the same job on
    LinkedIn and eFinancialCareers is one listing.

The same title at the same company in several cities of one country (London, Edinburgh and
Stirling), or with several listing IDs (one LinkedIn posting per city), is one job: you apply
once. Its other cities are kept in also_in and shown next to the location.

Listings are kept apart, even with similar titles, when the company, country, seniority or
employment type differ, or when one was posted more than REPOST_DAYS after the other (a new
opening).

Of several copies of one listing, the most complete is kept (see completeness()).

Seed the store from past output with:
    python -m jobscraper.dedup seed [--git] [--jobs-json] [--excel FILE ...]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from .models import _company_key, _norm
from .util import save_text

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
SEEN_STORE = ROOT / "data" / "seen_listings.json"
NO_NEW_MESSAGE = "No new unique items found. All results were duplicates of previously identified listings."
# Two sightings of the same title more than this many days apart are two openings.
REPOST_DAYS = 180
TITLE_SIMILARITY = 0.88

# ---------------------------------------------------------------- links and IDs

_TRACKING = {
    "gclid", "fbclid", "msclkid", "dclid", "yclid", "mc_cid", "mc_eid", "_hsenc", "_hsmi", "igshid",
    "ref", "refid", "referer", "referrer", "trk", "trkinfo", "trackingid", "tracking", "lipi", "midtoken",
    "midsig", "eid", "originalsubdomain", "position", "pagenum", "from", "src", "source", "sourcetype",
    "source_id", "sid", "cmp", "campaign", "campaignid", "ebp", "alid", "tk", "vjs", "advn", "adid",
    "sponsored", "xpse", "xfps", "xkcb", "cf-turnstile-response", "share", "shared", "feed", "geoid",
    "keywords", "location", "f_tpr", "f_e", "start", "trackingtag", "codes", "gh_src", "lever-source",
    "lever-origin", "iis", "iisn", "s", "_ga", "_gl", "hl", "lang", "locale",
}
_LINKEDIN_JOB = re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?#]*?-)?(\d{6,})", re.I)
_ID_PATTERNS = [
    ("linkedin", re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?#]*?-)?(\d{6,})", re.I)),
    ("linkedin", re.compile(r"linkedin\.com/jobs/[^?#]*[?&]currentjobid=(\d{6,})", re.I)),
    ("indeed", re.compile(r"indeed\.[a-z.]+/[^#]*?[?&]v?jk=([0-9a-f]{12,20})", re.I)),
    ("efc", re.compile(r"efinancialcareers\.[a-z.]+/[^?#]*?\.id(\d{5,})", re.I)),
    ("greenhouse", re.compile(r"greenhouse\.io/[^?#]*?/jobs/(\d{5,})", re.I)),
    ("greenhouse", re.compile(r"[?&]gh_jid=(\d{5,})", re.I)),
    ("lever", re.compile(r"lever\.co/[^/?#]+/([0-9a-f-]{36})", re.I)),
    ("ashby", re.compile(r"ashbyhq\.com/[^/?#]+/([0-9a-f-]{36})", re.I)),
    ("smartrecruiters", re.compile(r"smartrecruiters\.com/[^/?#]+/(\d{6,})", re.I)),
    ("workday", re.compile(r"myworkdayjobs\.com/[^?#]*/job/[^?#]*_([A-Za-z]*-?\d{4,}(?:-\d+)?)(?:[/?#]|$)", re.I)),
    ("oracle", re.compile(r"oraclecloud\.com/[^?#]*/(?:job|requisitions/preview)/(\d{4,})", re.I)),
    ("nhs", re.compile(r"jobs\.nhs\.uk/[^?#]*/jobadvert/([A-Za-z0-9-]{5,})", re.I)),
    ("civilservice", re.compile(r"civilservicejobs\.service\.gov\.uk/[^#]*[?&;]jcode=(\d{4,})", re.I)),
]
# Workday and Oracle IDs are numbered per employer, so they only match at the same employer.
_PER_EMPLOYER = {"workday", "oracle"}


def normalize_url(url: str) -> str:
    """The link with everything that varies between sightings of one listing removed."""
    url = (url or "").strip()
    if not url:
        return ""
    m = _LINKEDIN_JOB.search(url)
    if m:
        return f"linkedin.com/jobs/view/{m.group(1)}"
    parts = urlsplit(url if "//" in url else "https://" + url)
    host = (parts.hostname or "").lower()
    host = re.sub(r"^(www\d?|m)\.", "", host)
    if host.endswith("linkedin.com"):
        host = "linkedin.com"
    path = re.sub(r"/+", "/", parts.path or "").rstrip("/")
    if host.endswith("indeed.com") or ".indeed." in host:
        host = "indeed.com"  # uk.indeed.com/viewjob?jk=X and www.indeed.com/viewjob?jk=X are one listing
    query = sorted(
        (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING
    )
    return host + path + ("?" + urlencode(query) if query else "")


def listing_ids(url: str, company: str = "") -> set[str]:
    ids = set()
    for platform, pattern in _ID_PATTERNS:
        for m in pattern.finditer(url or ""):
            value = m.group(1).lower()
            if platform in _PER_EMPLOYER:
                ids.add(f"{platform}:{_company_key(company)}:{value}")
            else:
                ids.add(f"{platform}:{value}")
    return ids


def _platform(listing_id: str) -> str:
    return listing_id.rsplit(":", 1)[0]


# ---------------------------------------------------------------- titles and locations

_ABBREVIATIONS = {
    "sr": "senior", "snr": "senior", "jr": "junior", "jnr": "junior", "mgr": "manager", "assoc": "associate",
    "asst": "assistant", "quant": "quantitative", "quants": "quantitative", "dev": "developer",
    "eng": "engineer", "engr": "engineer", "mgmt": "management", "mngt": "management", "dept": "department",
    "intl": "international", "fx": "foreign exchange", "ib": "investment banking", "am": "asset management",
    "programme": "program", "programmes": "program", "programs": "program", "analysts": "analyst",
    "internships": "internship", "interns": "intern", "grad": "graduate", "graduates": "graduate",
    "modelling": "modeling", "centre": "center", "organisation": "organization", "optimisation": "optimization",
    "&": "and", "2nd": "ii", "3rd": "iii", "1st": "i",
}
_FILLER = {"the", "a", "an", "of", "for", "in", "at", "to", "and", "with", "role", "position", "job",
           "opportunity", "vacancy", "hybrid", "onsite", "on", "site", "office", "based", "new", "m", "f",
           "d", "w", "x", "h", "mfd", "mwd", "fmx", "hf", "all", "genders", "gn"}
_GENDER_TAG = re.compile(r"\((?:[mfwdhx]\s*/\s*){1,3}[mfwdhx]\)|\b(?:[mfwdhx]/){1,3}[mfwdhx]\b|\(all genders?\)", re.I)
_REQ_TAG = re.compile(r"[\[(]\s*(?:req(?:uisition)?|ref(?:erence)?|job)?\s*(?:id|no\.?|#)?\s*:?\s*"
                      r"[A-Z]{0,4}-?\d{4,}[\])]|\b(?:req|ref|jr|r)[-#: ]?\d{5,}\b", re.I)

_SENIORITY = [
    ("intern", r"intern|internship|placement|summer analyst|industrial|work experience|insight"),
    ("graduate", r"graduate|trainee|apprentice\w*|entry level|new grad|campus|early careers?|off cycle"),
    ("junior", r"junior"),
    ("associate", r"associate"),
    ("senior", r"senior"),
    ("lead", r"lead|principal|staff"),
    ("vp", r"vp|vice president|avp|svp|evp|director|head|manager|chief|md"),
    ("level", r"(?:i{1,3}|iv|[1-4])"),
]
_SENIORITY = [(name, re.compile(rf"\b(?:{p})\b")) for name, p in _SENIORITY]
_EMPLOYMENT = [
    ("internship", re.compile(r"\b(?:intern|internship|placement|summer analyst|work experience)\b")),
    ("apprenticeship", re.compile(r"\bapprentice\w*\b")),
    ("contract", re.compile(r"\b(?:contract|contractor|temporary|temp|fixed term|ftc|interim|freelance|"
                            r"maternity cover|secondment|\d+ months?)\b")),
    ("part-time", re.compile(r"\bpart time\b")),
]


@lru_cache(maxsize=65536)
def clean_title(title: str) -> str:
    t = _GENDER_TAG.sub(" ", title or "")
    t = _REQ_TAG.sub(" ", t)
    t = _norm(t.replace("&", " and ").replace("-", " ").replace("/", " "))
    words = []
    for w in t.split():
        words.extend(_ABBREVIATIONS.get(w, w).split())
    return " ".join(words)


@lru_cache(maxsize=65536)
def title_tokens(title: str, location: str = "") -> frozenset[str]:
    words = set(clean_title(title).split()) - _FILLER
    # "Quant Analyst - London" at a London job is "Quant Analyst".
    city_words = set(_norm(_city(location)).split()) | set(_norm(_country(location)).split())
    trimmed = words - city_words
    return frozenset(trimmed or words)


@lru_cache(maxsize=65536)
def seniority(title: str) -> str:
    t = clean_title(title)
    return ",".join(sorted({name for name, p in _SENIORITY if p.search(t)}))


@lru_cache(maxsize=65536)
def employment_type(title: str) -> str:
    t = clean_title(title)
    for name, p in _EMPLOYMENT:
        if p.search(t):
            return name
    return "permanent"


_COUNTRY_ALIASES = {
    "uk": "uk", "united kingdom": "uk", "england": "uk", "scotland": "uk", "wales": "uk", "great britain": "uk",
    "northern ireland": "uk", "gb": "uk", "us": "us", "usa": "us", "united states": "us",
    "united states of america": "us", "hong kong": "hk", "hong kong sar": "hk", "hk": "hk",
    "the netherlands": "nl", "netherlands": "nl", "nl": "nl", "holland": "nl", "deutschland": "de",
    "germany": "de", "de": "de", "singapore": "sg", "sg": "sg", "switzerland": "ch", "schweiz": "ch",
    "france": "fr", "ireland": "ie", "canada": "ca", "australia": "au", "japan": "jp", "uae": "ae",
}
_CITY_NOISE = re.compile(r"\b(?:greater|metropolitan|metro|area|city of|region|county|district|borough)\b")
_CITY_ALIASES = {"new york city": "new york", "nyc": "new york", "city london": "london",
                 "london city": "london", "frankfurt am main": "frankfurt", "frankfurt main": "frankfurt",
                 "zurich": "zurich", "munchen": "munich", "muenchen": "munich", "koln": "cologne",
                 "koeln": "cologne", "wien": "vienna", "geneve": "geneva", "den haag": "the hague",
                 "s gravenhage": "the hague", "milano": "milan", "roma": "rome", "praha": "prague",
                 "warszawa": "warsaw", "lisboa": "lisbon", "bruxelles": "brussels", "brussel": "brussels",
                 "dusseldorf": "dusseldorf", "duesseldorf": "dusseldorf", "gothenburg": "goteborg",
                 "kobenhavn": "copenhagen", "luxemburg": "luxembourg"}
_REMOTE = re.compile(r"\b(?:remote|anywhere|worldwide|work from home|wfh)\b", re.I)


def _segments(location: str) -> list[str]:
    return [s.strip() for s in re.split(r"[,;|/]| - ", location or "") if s.strip()]


@lru_cache(maxsize=65536)
def _country(location: str) -> str:
    from .sponsor_registers import country_of
    known = country_of(location)
    if known:
        return known.lower()
    segs = _segments(location)
    for seg in reversed(segs):
        n = _norm(seg)
        if n in _COUNTRY_ALIASES:
            return _COUNTRY_ALIASES[n]
    return _norm(segs[-1]) if len(segs) > 1 else ""


def _fold(text: str) -> str:
    """München -> Munchen, Zürich -> Zurich."""
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()


@lru_cache(maxsize=65536)
def _city(location: str) -> str:
    segs = _segments(location)
    if not segs:
        return ""
    first = _norm(_fold(segs[0]))
    # "Madrid Paseo Castellana 18": a street address after the city name.
    first = re.sub(r"^(\D+?)\s+(?:paseo|calle|via|rue|avenue|ave|street|st|strasse|platz|road|rd)\b.*$", r"\1", first)
    if first in _COUNTRY_ALIASES or _REMOTE.search(first):
        return ""  # only a country, or "Remote"
    first = _CITY_ALIASES.get(first, first)
    first = re.sub(r"\s+", " ", _CITY_NOISE.sub(" ", first)).strip()
    return _CITY_ALIASES.get(first, first)


@lru_cache(maxsize=65536)
def location_key(location: str) -> str:
    """Country and city: "London, England, United Kingdom" and "London, UK" are both "uk/london"."""
    remote = "remote" if _REMOTE.search(location or "") else ""
    return "/".join(p for p in (_country(location), _city(location), remote) if p) or _norm(location)


def locations_compatible(a: str, b: str) -> bool:
    """Same place, one of them perhaps written less precisely ("United Kingdom" and "London, UK")."""
    ka, kb = location_key(a), location_key(b)
    if ka == kb:
        return True
    ca, cb = _country(a), _country(b)
    if ca and cb and ca != cb:
        return False
    if bool(_REMOTE.search(a or "")) != bool(_REMOTE.search(b or "")):
        return False
    city_a, city_b = _city(a), _city(b)
    return not city_a or not city_b or city_a == city_b


def same_country(a: str, b: str) -> bool:
    """Both locations are in one country, or one of them names no country ("2 Locations",
    "Remote", a street address): the same job in another city of that country is one job."""
    ca, cb = _country(a), _country(b)
    return not ca or not cb or ca == cb


# ---------------------------------------------------------------- matching


@dataclass
class Listing:
    """What is remembered about one listing that was shown."""
    title: str
    company: str
    location: str
    url: str = ""
    apply_url: str = ""
    posted: str = ""            # ISO date
    first_shown: str = ""       # ISO time of the run that first showed it
    last_seen: str = ""
    kind: str = "job"           # job, startup
    also_in: list[str] = field(default_factory=list)  # other cities the same job was listed in
    ids: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)

    @classmethod
    def of(cls, item, kind: str = "job", when: str = "") -> "Listing":
        posted = getattr(item, "posted", None)
        url, apply_url = getattr(item, "url", "") or "", getattr(item, "apply_url", "") or ""
        rec = cls(title=item.title, company=item.company, location=item.location or "", url=url,
                  apply_url=apply_url, posted=posted.isoformat() if isinstance(posted, date) else (posted or ""),
                  first_shown=when, last_seen=when, kind=kind)
        rec.urls = sorted({u for u in (normalize_url(url), normalize_url(apply_url)) if u})
        rec.ids = sorted(listing_ids(url, item.company) | listing_ids(apply_url, item.company))
        rec.also_in = list(getattr(item, "also_in", None) or [])
        return rec

    # derived, not saved
    @property
    def exact_key(self) -> str:
        return f"{_norm(self.title)}|{_company_key(self.company)}|{location_key(self.location)}"

    @property
    def company_key(self) -> str:
        return _company_key(self.company)


_REQUIRED = ("title", "company", "location")


def ids_conflict(a: Listing, b: Listing) -> bool:
    """Both have an ID on the same platform and the IDs differ: two different postings."""
    by_platform_a: dict[str, set[str]] = {}
    for i in a.ids:
        by_platform_a.setdefault(_platform(i), set()).add(i)
    for i in b.ids:
        mine = by_platform_a.get(_platform(i))
        if mine and i not in mine:
            return True
    return False


def _dates_apart(a: Listing, b: Listing) -> bool:
    if not a.posted or not b.posted:
        return False
    try:
        return abs((date.fromisoformat(a.posted[:10]) - date.fromisoformat(b.posted[:10])).days) > REPOST_DAYS
    except ValueError:
        return False


def titles_match(a: Listing, b: Listing) -> bool:
    if seniority(a.title) != seniority(b.title) or employment_type(a.title) != employment_type(b.title):
        return False
    ta, tb = title_tokens(a.title, a.location), title_tokens(b.title, b.location)
    if ta == tb:
        return True
    if not ta or not tb:
        return False
    if {w for w in ta if w.isdigit()} != {w for w in tb if w.isdigit()}:
        return False  # "Graduate Programme 2026" and "2027" are two intakes
    # Words that differ only by a typo or spelling ("Quantitative" / "Quantative") count as the same.
    only_a, only_b = set(ta - tb), set(tb - ta)
    pairs = 0
    for w in list(only_a):
        twin = next((v for v in only_b if min(len(w), len(v)) >= 4
                     and SequenceMatcher(None, w, v).ratio() >= TITLE_SIMILARITY), None)
        if twin:
            only_a.discard(w)
            only_b.discard(twin)
            pairs += 1
    if only_a and only_b:
        return False  # a word swapped for another ("Debt" / "Equity Capital Markets"): a different role
    return (len(ta & tb) + pairs) / (len(ta | tb) - pairs) >= 0.8


def same_listing(a: Listing, b: Listing) -> bool:
    if set(a.urls) & set(b.urls) or set(a.ids) & set(b.ids):
        return True
    if not a.company_key or a.company_key != b.company_key or _dates_apart(a, b):
        return False  # no company name to compare: only the link or ID can tell
    if a.exact_key == b.exact_key:
        return True
    # Different listing IDs or cities don't make two jobs: one posting per city is still one job.
    return same_country(a.location, b.location) and titles_match(a, b)


class SeenStore:
    """Every listing shown by an earlier run, with indexes for quick matching."""

    def __init__(self, path: Path = SEEN_STORE):
        self.path = path
        self.listings: list[Listing] = []
        self._by_url: dict[str, int] = {}
        self._by_id: dict[str, int] = {}
        self._by_company: dict[str, list[int]] = {}
        self._pos: dict[int, int] = {}
        if path.exists():
            raw = json.loads(path.read_text())
            for rec in raw.get("listings", []):
                self._index(Listing(**{k: v for k, v in rec.items() if k in Listing.__dataclass_fields__}))

    def __len__(self) -> int:
        return len(self.listings)

    def _index(self, rec: Listing) -> None:
        i = len(self.listings)
        self.listings.append(rec)
        self._pos[id(rec)] = i
        for u in rec.urls:
            self._by_url.setdefault(u, i)
        for x in rec.ids:
            self._by_id.setdefault(x, i)
        self._by_company.setdefault(rec.company_key, []).append(i)

    def find(self, item, kind: str = "job") -> Listing | None:
        """The earlier listing this item duplicates, or None if it is new."""
        rec = item if isinstance(item, Listing) else Listing.of(item, kind)
        for u in rec.urls:
            if u in self._by_url:
                return self.listings[self._by_url[u]]
        for x in rec.ids:
            if x in self._by_id:
                return self.listings[self._by_id[x]]
        for i in self._by_company.get(rec.company_key, []):
            if same_listing(rec, self.listings[i]):
                return self.listings[i]
        return None

    def add(self, item, kind: str = "job", when: str = "") -> bool:
        """Remember an item that was shown. Returns False when it was already known."""
        when = when or _now()
        rec = item if isinstance(item, Listing) else Listing.of(item, kind, when)
        known = self.find(rec)
        if known:
            known.last_seen = max(known.last_seen, when)
            for loc in [rec.location, *rec.also_in]:
                if loc and location_key(loc) not in {location_key(x) for x in [known.location, *known.also_in]}:
                    known.also_in.append(loc)
            new_urls = [u for u in rec.urls if u not in known.urls]
            new_ids = [x for x in rec.ids if x not in known.ids]
            known.urls = sorted(set(known.urls) | set(new_urls))
            known.ids = sorted(set(known.ids) | set(new_ids))
            i = self._pos[id(known)]
            for u in new_urls:
                self._by_url.setdefault(u, i)
            for x in new_ids:
                self._by_id.setdefault(x, i)
            return False
        self._index(rec)
        return True

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # One listing per line, so each run's commit shows only the lines it added or changed.
        rows = [json.dumps({k: v for k, v in vars(r).items() if v not in ("", []) or k in _REQUIRED}, ensure_ascii=False,
                           sort_keys=True) for r in self.listings]
        note = json.dumps("Every job and startup role shown in an earlier email or Excel file. "
                          "See jobscraper/dedup.py.")
        save_text(self.path, f'{{"note": {note},\n"listings": [\n' + ",\n".join(rows) + "\n]}\n")


# ---------------------------------------------------------------- within one run


def completeness(item) -> tuple:
    """Higher is better: dated, most recent, has the employer's link, a description, a precise location."""
    posted = getattr(item, "posted", None)
    return (
        posted is not None,
        posted.toordinal() if isinstance(posted, date) else 0,
        bool(getattr(item, "apply_url", "")),
        bool(getattr(item, "description_checked", False)),
        len(getattr(item, "description", "") or ""),
        bool(_city(item.location or "")),
        sum(1 for v in vars(item).values() if v not in (None, "", [], False, 0)),
        -len(item.title or ""),  # the shorter title is usually the clean one
    )


def collapse(items: list, kind: str = "job") -> list:
    """One copy of each listing: the most complete, with the other copies' sources and links merged in."""
    groups: list[tuple[Listing, list]] = []
    by_company: dict[str, list[int]] = {}
    for item in items:
        rec = Listing.of(item, kind)
        for gi in by_company.get(rec.company_key, []):
            if same_listing(rec, groups[gi][0]):
                groups[gi][0].urls = sorted(set(groups[gi][0].urls) | set(rec.urls))
                groups[gi][0].ids = sorted(set(groups[gi][0].ids) | set(rec.ids))
                groups[gi][1].append(item)
                break
        else:
            by_company.setdefault(rec.company_key, []).append(len(groups))
            groups.append((rec, [item]))
    out = []
    for _, copies in groups:
        best = max(copies, key=completeness)
        here = location_key(best.location)
        others = []
        for c in copies:
            loc = (c.location or "").strip()
            if loc and location_key(loc) != here and location_key(loc) not in {location_key(o) for o in others}:
                others.append(loc)
        if hasattr(best, "also_in"):
            best.also_in = list(dict.fromkeys(list(getattr(best, "also_in", None) or []) + others))
        for other in copies:
            if other is best:
                continue
            for attr in ("apply_url", "description", "government"):
                if hasattr(best, attr) and not getattr(best, attr) and getattr(other, attr, None):
                    setattr(best, attr, getattr(other, attr))
            if hasattr(best, "sources"):
                best.sources = sorted(set(best.sources or [best.source]) | set(getattr(other, "sources", None) or
                                                                             [getattr(other, "source", "")]) - {""})
            if hasattr(best, "remote"):
                best.remote = best.remote or getattr(other, "remote", False)
        out.append(best)
    if len(out) < len(items):
        log.info("Merged %d duplicate %s listings within this run", len(items) - len(out), kind)
    return out


def collapse_listings(listings: list[Listing]) -> list[Listing]:
    """Remembered listings with duplicates merged (the store holds a few from before the
    looser rules): the earliest sighting is kept, with the other cities in also_in."""
    out: list[Listing] = []
    by_company: dict[str, list[int]] = {}
    for rec in sorted(listings, key=lambda r: r.first_shown or ""):
        for i in by_company.get(rec.company_key, []):
            keep = out[i]
            if same_listing(rec, keep):
                for loc in [rec.location, *rec.also_in]:
                    if loc and location_key(loc) not in {location_key(x) for x in [keep.location, *keep.also_in]}:
                        keep.also_in = [*keep.also_in, loc]
                break
        else:
            by_company.setdefault(rec.company_key, []).append(len(out))
            out.append(Listing(**{k: (list(v) if isinstance(v, list) else v) for k, v in vars(rec).items()}))
    return out


def only_new(items: list, seen: SeenStore, kind: str = "job") -> tuple[list, int]:
    """(items not shown in any earlier run, how many were duplicates of earlier ones)."""
    new = [i for i in items if seen.find(i, kind) is None]
    return new, len(items) - len(new)


def _now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


# ---------------------------------------------------------------- seeding from earlier output


@dataclass
class _Row:
    title: str
    company: str
    location: str
    url: str = ""
    apply_url: str = ""
    posted: date | None = None


def _rows_from_jobs_json(raw: dict) -> list[tuple[_Row, str]]:
    out = []
    for rec in raw.values():
        if not rec.get("emailed") or not rec.get("title"):
            continue
        posted = date.fromisoformat(rec["posted"]) if rec.get("posted") else None
        out.append((_Row(rec["title"], rec.get("company", ""), rec.get("location", ""), rec.get("url", ""),
                         rec.get("apply_url", ""), posted), rec.get("first_seen", "")))
    return out


def seed_from_jobs_json(seen: SeenStore, path: Path) -> int:
    rows = _rows_from_jobs_json(json.loads(path.read_text()))
    return sum(seen.add(r, "job", when or _now()) for r, when in rows)


def seed_from_git(seen: SeenStore, repo: Path = ROOT, rel: str = "data/jobs.json") -> int:
    """Every version of data/jobs.json in git history, so jobs pruned after 30 days count too."""
    revs = subprocess.run(["git", "-C", str(repo), "log", "--format=%H", "--", rel],
                          capture_output=True, text=True, check=True).stdout.split()
    added = 0
    for rev in reversed(revs):
        blob = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{rel}"], capture_output=True, text=True)
        if blob.returncode:
            continue
        try:
            raw = json.loads(blob.stdout)
        except json.JSONDecodeError:
            continue
        added += sum(seen.add(r, "job", when or _now()) for r, when in _rows_from_jobs_json(raw))
    return added


def seed_from_excel(seen: SeenStore, path: Path) -> int:
    """Rows of an Excel file this scraper wrote (every sheet with job or startup rows)."""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=False)
    stamp = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})", path.name)
    when = f"{stamp.group(1)}T{stamp.group(2)}:{stamp.group(3)}:00" if stamp else _now()
    added = 0
    for ws in wb.worksheets:
        header = [str(c.value or "") for c in ws[1]]
        col = {h: i for i, h in enumerate(header)}
        title_col = col.get("Job Title", col.get("Role"))
        company_col = col.get("Company", col.get("Firm"))
        if title_col is None or company_col is None or "Location" not in col:
            continue
        kind = "startup" if "Firm" in col else "job"
        for row in ws.iter_rows(min_row=2):
            title, company = row[title_col].value, row[company_col].value
            if not title or not company:
                continue

            def link(name):
                if name not in col:
                    return ""
                cell = row[col[name]]
                if cell.hyperlink is not None and cell.hyperlink.target:
                    return cell.hyperlink.target
                v = str(cell.value or "")
                return v if v.startswith("http") else ""

            listing = link("Job Listing") or link("Apply")
            apply = link("Apply Link")
            posted = row[col["Posted"]].value if "Posted" in col else None
            if isinstance(posted, datetime):
                posted = posted.date()
            elif not isinstance(posted, date):
                posted = None
            r = _Row(str(title), str(company), str(row[col["Location"]].value or ""), listing or apply,
                     apply if listing else "", posted)
            added += seen.add(r, kind, when)
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    seed = sub.add_parser("seed", help="remember listings from earlier output")
    seed.add_argument("--git", action="store_true", help="every emailed job in the git history of data/jobs.json")
    seed.add_argument("--jobs-json", action="store_true", help="emailed jobs in data/jobs.json")
    seed.add_argument("--excel", nargs="*", default=[], help="Excel files this scraper wrote")
    sub.add_parser("stats", help="how many listings are remembered")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    seen = SeenStore()
    if args.cmd == "stats":
        print(f"{len(seen)} listings remembered in {SEEN_STORE}")
        return
    before = len(seen)
    if args.git:
        log.info("git history: %d new listings", seed_from_git(seen))
    if args.jobs_json:
        log.info("data/jobs.json: %d new listings", seed_from_jobs_json(seen, ROOT / "data" / "jobs.json"))
    for f in args.excel:
        log.info("%s: %d new listings", f, seed_from_excel(seen, Path(f)))
    seen.save()
    log.info("%d listings remembered (%d added)", len(seen), len(seen) - before)


if __name__ == "__main__":
    main()
