"""Relevance, seniority, location, experience and visa sponsorship checks."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Job

# Words ignored when matching a keyword against a job title.
GENERIC = {
    "analyst", "associate", "junior", "graduate", "grad", "entry", "level", "trainee",
    "intern", "internship", "officer", "specialist", "the", "and", "of", "for", "in",
    "programme", "program", "scheme", "i", "ii",
}
# Different spellings that should count as the same word.
SYNONYMS = {
    "quantitative": "quant", "quants": "quant",
    "commodity": "commodities",
    "derivative": "derivatives",
    "controller": "control", "controllers": "control",
    "valuations": "valuation",
}


# One-word keywords that only count when the full keyword phrase is in the title.
LOOSE_WORDS = {"credit", "options", "rates", "bond", "margin", "collateral", "exposure", "desk",
               "pricing", "valuation", "trading", "volatility"}


# "Desk" in these titles is an IT or office desk, not a trading desk: "Help Desk Analyst",
# "Service Desk Analyst", "IT Desk Support", or a sales "Deal Desk Analyst". They never count as a
# desk analyst or desk strategist.
_NON_TRADING_DESK = re.compile(
    r"\b(?:help|service|it|support|front|reception|customer|technical|tech|travel|hot|cash|information|info|deals?|bid|lock|first|"
    r"user|client\s+service|deskside)\s*[-/]?\s*desk\b|\bdesk\s*(?:side|top|support|technician|engineer)\b", re.I)


def tokens(text: str) -> list[str]:
    text = (text or "").lower().replace("p&l", " pnl ").replace("p & l", " pnl ")
    words = re.findall(r"[a-z0-9]+", text)
    return [SYNONYMS.get(w, w) for w in words]


_GRAD_SCHEME = re.compile(
    r"\bgrad(?:uate)?\s+(?:programmes?|programs?|schemes?|analysts?|trainees?|rotational|development|leadership|"
    r"associates?|intake|opportunit(?:y|ies))\b|\b(?:analyst|associate)\s+(?:programmes?|programs?)\b"
    r"|\b(?:graduate|grad)\b.*\b20\d\d\b|\bnew\s+grad(?:uate)?s?\b|\bfuture\s+talent\b",
    re.I,
)
_GRAD_FINANCE = re.compile(
    r"\b(?:financ\w*|markets?|banking|bank|investment\w*|invest|trading|trader|risk|quant\w*|treasury|credit|"
    r"capital|asset|wealth|securities|fixed\s+income|equit(?:y|ies)|derivatives|economics?|valuation|"
    r"corporate\s+finance|m&a|research|fund|private\s+equity|insurance|analytics)\b",
    re.I,
)


_INTERNSHIP = re.compile(
    r"\bintern(?:ship)?s?\b|\bplacements?\b|\bsummer\s+(?:analysts?|associates?|programmes?|programs?)\b"
    r"|\boff[-\s]cycle\b|\bwork\s+experience\b|\binsight\s+(?:programmes?|programs?|weeks?)\b|\bspring\s+week\b"
    r"|\bstagiaire\b|\bstage\s+(?:en|de|d)\b|\bpraktik\w*|\bwerkstudent\w*",
    re.I,
)
# Risk areas and sectors for internships: lending, payments, wealth-tech, insurtech,
# market infrastructure, crypto, climate/energy, plus the usual finance areas.
_INTERN_FIELD = re.compile(
    r"\b(?:risk|credit|default|scorecards?|portfolio|fraud|transactions?|operational|aml|anti[-\s]money|"
    r"financial\s+crime|kyc|compliance|suitability|concentration|markets?|pricing|claims|catastrophe|cat\s+model\w*|"
    r"underwriting|actuar\w*|clearing|counterparty|margin\w*|collateral|exchanges?|crypto\w*|digital\s+assets?|"
    r"blockchain|liquidity|stress|climate|energy|commodit\w*|scenario|esg|sustainab\w*|quant\w*|"
    r"modell?\w*|statistic\w*|data\s+scien\w*|analytics|financ\w*|investment\w*|trading|treasury|"
    r"valuation|derivatives|fixed\s+income|equit(?:y|ies)|asset|wealth|banking|economics?|lending|payments?|"
    r"insurance|fintech|insurtech|capital)\b",
    re.I,
)


def is_internship(title: str) -> bool:
    return bool(_INTERNSHIP.search(title or ""))


def is_graduate_scheme(title: str) -> bool:
    return bool(_GRAD_SCHEME.search(title or ""))


@dataclass
class RoleMatcher:
    roles: list[dict]

    def __post_init__(self) -> None:
        self._rules: list[tuple[frozenset[str], dict, str]] = []
        self._grad_role = next((r for r in self.roles if r.get("graduate_scheme")), None)
        self._intern_role = next((r for r in self.roles if r.get("internship")), None)
        for role in self.roles:
            if role.get("graduate_scheme") or role.get("internship"):
                continue
            for kw in role["keywords"]:
                core = frozenset(t for t in tokens(kw) if t not in GENERIC)
                if core:
                    self._rules.append((core, role, kw))
        # Most specific keywords first, so "Market Risk Analyst" wins over "Risk Analyst".
        self._rules.sort(key=lambda r: (-len(r[0]), r[1]["tier"]))

    def match(self, title: str, target_firm: str = "", government: str = "") -> tuple[dict, str] | None:
        found = self._match_role(title)
        if found:
            return found
        # UK government jobs: any finance, economics, data, risk or audit title.
        if government and _GOV_TITLE.search(title or ""):
            return GOV_ROLE, "government"
        # Graduate schemes: in a finance area, or at one of the target institutions.
        if self._grad_role and is_graduate_scheme(title) and (target_firm or _GRAD_FINANCE.search(title)):
            return self._grad_role, "graduate scheme"
        # Internships: the title must name one of the risk areas, sectors or finance fields.
        if self._intern_role and is_internship(title) and _INTERN_FIELD.search(title):
            return self._intern_role, "internship"
        return None

    def _match_role(self, title: str) -> tuple[dict, str] | None:
        title_list = tokens(title)
        title_tokens = set(title_list)
        title_text = " " + " ".join(title_list) + " "
        it_desk = bool(_NON_TRADING_DESK.search(title or ""))
        for core, role, kw in self._rules:
            if not core <= title_tokens:
                continue
            if it_desk and "desk" in core:
                continue
            # A few one-word keywords ("Credit Analyst", "Options Analyst") are too loose on
            # their own, so for those the whole phrase has to appear in the title.
            if len(core) == 1 and core <= LOOSE_WORDS and f" {' '.join(tokens(kw))} " not in title_text:
                continue
            return role, kw
        return None


GOV_ROLE = {"id": "GOV", "tier": 2, "category": "Government", "title": "Government Job", "keywords": []}
_GOV_TITLE = re.compile(
    r"\b(analy[sz]\w*|financ\w*|economi\w*|statistic\w*|data|risk|audit\w*|actuar\w*|account\w*|"
    r"treasury|invest\w*|pension\w*|budget\w*|costing|payroll|commercial|procurement|purchas\w*|"
    r"insight|intelligence|modell?\w*|forecast\w*|policy|graduate|fast ?stream|"
    r"quantitative|operational research|research officer|business support)\b", re.I)
# Civil Service grades and NHS bands above entry level.
_GOV_SENIOR = re.compile(
    r"\b(band ?(?:7|8 ?[a-d]?|9)|b ?[789]|grade ?[67]|g[67]|scs\d?|seo|deputy director)\b", re.I)


def is_senior_government(title: str) -> bool:
    return bool(_GOV_SENIOR.search(title or ""))


def is_senior(title: str, senior_words: list[str]) -> bool:
    t = " " + " ".join(re.findall(r"[a-z0-9]+", title.lower())) + " "
    return any(f" {w} " in t for w in senior_words)


def is_excluded_location(location: str, excluded: list[str]) -> bool:
    """A place ending in "$" only counts as the last part of the location (the country),
    so "Amman, Jordan" is excluded but "Jordan, MN" is not."""
    loc = (location or "").lower()
    last = loc.split(",")[-1].strip()
    for place in excluded:
        if place.endswith("$"):
            if last == place[:-1].lower():
                return True
        elif re.search(rf"\b{re.escape(place.lower())}\b", loc):
            return True
    return False


_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|to|–)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b", re.I)
_EXPERIENCE = re.compile(r"experience|exp\b|background|track record", re.I)
# Not a request: an age ("18 years of age"), a contract length ("2 year programme"), or the
# employer talking about itself ("we have over 20 years of experience", "our 18 years in pharma").
_NOT_ASKED = re.compile(r"years? old|years? of age|year (?:programme|program|contract|scheme|rotation)", re.I)
_ABOUT_EMPLOYER = re.compile(
    r"\b(?:we|we've|we're|we have|our|us|has|have been|founded|established|history|heritage|legacy|decades|"
    r"celebrat\w*|serving|trusted|since|leader|leading|pioneer\w*)\b", re.I)
_ABOUT_YOU = re.compile(r"\b(?:you|your|you'll|candidates?|applicants?|minimum|min\.?|at least|required|requires?|must)\b", re.I)
# Experience the employer would like but doesn't require. Such jobs are kept and flagged.
_PREFERRED = re.compile(
    r"\b(?:preferred|preferable|preferably|desirable|desired|nice[- ]to[- ]have|a plus|an advantage|advantageous|"
    r"beneficial|bonus|ideally|ideal candidate|not (?:essential|required|mandatory)|would be helpful|helpful but)\b", re.I)


def _sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.;!?•·▪●])\s+|\s[-*]\s|\n", text or "")


def _year_mentions(description: str) -> list[tuple[int, bool]]:
    """Every 'N years (of) experience' the ad asks of the applicant: (N, only preferred?)."""
    found = []
    for sentence in _sentences(description):
        for m in _YEARS.finditer(sentence):
            n = int(m.group(1))
            window = sentence[max(0, m.start() - 60): m.end() + 60]
            if not 1 <= n <= 20 or not _EXPERIENCE.search(window) or _NOT_ASKED.search(window):
                continue
            before = sentence[max(0, m.start() - 50): m.start()]
            if _ABOUT_EMPLOYER.search(before) and not _ABOUT_YOU.search(before):
                continue
            found.append((n, bool(_PREFERRED.search(sentence))))
    return found


def years_required(description: str) -> int | None:
    """Smallest 'N years (of) experience' figure the ad requires, if any. Figures only marked
    as preferred or desirable don't count (see years_preferred)."""
    found = [n for n, preferred in _year_mentions(description) if not preferred]
    return min(found) if found else None


def years_preferred(description: str) -> int | None:
    """Smallest 'N years' figure the ad only prefers ("2+ years preferred")."""
    found = [n for n, preferred in _year_mentions(description) if preferred]
    return min(found) if found else None


# Recruitment agencies: real postings, but the hiring firm is hidden and they often
# re-post the same role many times.
_RECRUITER_WORDS = re.compile(
    r"\b(recruit\w*|staffing|talent|headhunt\w*|search|selection|executive search|resourcing|appointments|"
    r"personnel|employment|careers? agency|hr services)\b", re.I)
_RECRUITERS = {
    "oxford knight", "selby jennings", "mondrian alpha", "gravitas recruitment group", "hays", "michael page",
    "page executive", "robert walters", "robert half", "harnham", "morgan mckinley", "huxley", "durlston partners",
    "hunter bond", "nls", "anson mccade", "caspian one", "pinpoint partners", "odyssey search partners",
    "harrington starr", "joseph harry", "eka finance", "westbourne partners", "venture search", "paragon alpha",
    "stanton chase", "phaidon international", "jefferson frank", "glocomms", "hamlyn williams", "korn ferry",
    "goodman masson", "barclay simpson", "marks sattin", "hudson shribman", "investigo", "sthree",
    "fintech recruiters", "aston carter", "randstad", "adecco", "manpower", "kforce", "teksystems",
    "options group", "proactive appointments", "radley james", "ipsos jobs", "jobot", "cyber talent",
    "dlc partners", "tiro partners", "bruin", "quant capital", "vertex search", "trireme", "ascension",
}


def is_recruiter(company: str) -> bool:
    c = re.sub(r"[^a-z0-9 ]+", " ", (company or "").lower())
    c = re.sub(r"\s+", " ", c).strip()
    return any(c == r or c.startswith(r + " ") for r in _RECRUITERS) or bool(_RECRUITER_WORDS.search(c))


_NO_SPONSOR = [
    r"(?:no|not|n't|unable to|cannot|can ?not|will not|won't|do not|does not|don't|doesn't|are not able to|is not able to|aren't able to)"
    r"\s+(?:\w+\s+){0,4}(?:offer|provide|support|sponsor|consider)\w*\s+(?:\w+\s+){0,3}(?:visa|sponsor|work permit)",
    r"(?:visa |immigration |work )?sponsorship (?:is |will )?(?:not|unavailable|isn't)",
    r"not (?:be )?(?:able|eligible) (?:to|for) (?:\w+\s+){0,3}sponsor",
    r"without (?:the )?(?:need for |requiring |requirement for )?(?:\w+\s+){0,2}sponsorship",
    r"must (?:already )?(?:have|hold|possess) (?:the |a |full |valid |existing |current )*(?:right|authori[sz]ation|eligibility|permission) to work",
    r"(?:only|unable to) consider (?:\w+\s+){0,4}(?:right to work|work authori[sz]ation|citizens)",
    r"(?:us|u\.s\.) citizenship (?:is )?required",
    r"no (?:visa )?sponsorship",
    r"(?:not|n't|cannot|unable to) (?:\w+\s+){0,2}sponsor",
    r"sponsorship (?:is )?not (?:available|offered|provided|possible)",
]
_YES_SPONSOR = [
    r"(?:visa|immigration|work permit|h-?1b|skilled worker) sponsorship (?:is |will be |can be )?(?:available|provided|offered|possible|supported)",
    r"sponsorship (?:is |will be |can be )?(?:available|provided|offered|considered)",
    r"(?:we|will|can|able to|happy to|willing to|are able to) (?:\w+\s+){0,2}sponsor",
    r"(?:offer|provide|support)s? (?:\w+\s+){0,3}(?:visa|sponsorship|work permit)",
    r"open to (?:visa )?sponsorship",
    r"sponsorship (?:for|of) (?:the )?(?:right|visa|work)",
    r"relocation (?:and|&) visa",
    r"visa (?:support|assistance)",
    # NHS standard wording: "Applications from job seekers who require current Skilled Worker
    # sponsorship to work in the UK are welcome and will be considered"
    r"(?:require|need)\w* (?:\w+\s+){0,4}sponsorship (?:\w+\s+){0,6}(?:are |is )?welcome",
]


def sponsorship(description: str) -> tuple[str, str]:
    """Returns ("Yes" | "No" | "Not stated", the sentence that decided it)."""
    text = re.sub(r"\s+", " ", (description or "").lower())
    for pattern in _NO_SPONSOR:
        m = re.search(pattern, text)
        if m:
            return "No", _snippet(text, m)
    for pattern in _YES_SPONSOR:
        m = re.search(pattern, text)
        if m:
            return "Yes", _snippet(text, m)
    return "Not stated", ""


def _snippet(text: str, m: re.Match) -> str:
    return text[max(0, m.start() - 60): m.end() + 60].strip()


# Professional qualifications. Acronyms are matched case-sensitively ("CA" is also a US state,
# so it only counts next to words like "qualified" or another qualification).
_QUAL_ACRONYMS = r"ACA|ACCA|CIMA|CPA|CFA|FRM|PRM|CQF|CAIA|ICAEW|ICAS|CISA|CERA|CIPFA"
_QUALIFICATION = re.compile(
    rf"\b(?:{_QUAL_ACRONYMS})\b"
    r"|\bCA\s*(?:[-/,&]|and|or)\s*(?:ACA|ACCA|CIMA|CPA|CFA)\b|\b(?:ACA|ACCA|CIMA|CPA|CFA)\s*(?:[/,&]|or|and)\s*CA\b"
    r"|\b(?:qualified|newly[- ]qualified|part[- ]qualified)\s+CA\b|\bCA\s+(?:qualified|qualification|certified)\b"
    r"|(?i:\bchartered\s+(?:accountant|accountancy|financial\s+analyst|certified\s+accountant|management\s+accountant)"
    r"|\bcertified\s+public\s+accountant|\bfinancial\s+risk\s+manager|\bcertificate\s+in\s+quantitative\s+finance"
    r"|\bfellow(?:ship)?\s+of\s+the\s+(?:institute|society)\s+of\s+actuaries|\bqualified\s+actuary|\bIFoA\b"
    r"|\bprofessional\s+(?:accounting\s+)?qualification|\baccountancy\s+qualification|\bcharterholder)"
)
# Graduate schemes often pay for the exams: "we will support you to study for the ACA".
_QUAL_TRAINING = re.compile(
    r"support(?:s|ed)?\s+(?:you|your|for)|sponsor(?:s|ed)?\s+(?:you|your)|study(?:ing)?\s+(?:for|towards)|"
    r"fund(?:s|ed|ing)?\s+(?:your|the)|pay(?:s)?\s+for|opportunity\s+to\s+(?:gain|obtain|achieve|pursue|study|complete)|"
    r"(?:will|you'll|you\s+will)\s+(?:gain|obtain|achieve|complete|work\s+towards|study)|work\s+towards|"
    r"training\s+(?:contract|programme|program)|exam\s+support|study\s+leave|tuition",
    re.I,
)


def qualification_asked(description: str, title: str = "") -> str:
    """The professional qualification the posting asks for (e.g. "CFA"), or "" if none.
    Mentions where the employer offers to train you for it don't count."""
    m = _QUALIFICATION.search(title or "")
    if m:
        return m.group(0)
    text = description or ""
    for sentence in re.split(r"(?<=[.;!?•·▪●])\s+|\s[-*]\s|\n", text):
        m = _QUALIFICATION.search(sentence)
        if m and not _QUAL_TRAINING.search(sentence):
            return re.sub(r"\s+", " ", m.group(0))
    return ""


# Postings that ask for work experience in words rather than years ("proven experience in...").
_EXPERIENCE_ASKED = re.compile(
    r"\b(?:proven|prior|previous|demonstrable|demonstrated|significant|extensive|solid|substantial|"
    r"considerable|professional|industry|commercial|practical|hands[- ]on|relevant|post[- ]qualification|"
    r"work(?:ing)?|front[- ]office|buy[- ]side|sell[- ]side|trading|banking|audit)\s+(?:work\s+)?experience\b"
    r"|\b(?:experience|experienced)\s+(?:working\s+)?(?:in|within|as)\s+an?\s+(?:similar|comparable|equivalent)\s+role"
    r"|\b(?:you|candidates?|applicants?)\s+(?:will\s+|should\s+|must\s+)?(?:have|has|bring|possess)\s+"
    r"(?:\w+\s+){0,3}experience\s+(?:in|with|of|as|working)\b"
    r"|\bexperience\s+(?:[\w-]+\s+){0,6}?(?:is\s+|are\s+)?(?:required|essential|a\s+must|mandatory|necessary)\b",
    re.I,
)
# Not a request for experience: what the job offers, or experience a fresher already has.
_EXPERIENCE_FINE = re.compile(
    r"\b(?:intern(?:ship)?s?|placements?|summer|academic|coursework|university|degree|studies|projects?|"
    r"no\s+(?:prior\s+|previous\s+)?experience|not\s+(?:required|necessary|essential)|don'?t\s+need|do\s+not\s+need|"
    r"gain|gaining|get|build|develop|offer|offers|provide|give|you'?ll|you\s+will|opportunit(?:y|ies)|"
    r"learn|exposure|candidate\s+experience|customer\s+experience|user\s+experience|client\s+experience)\b",
    re.I,
)


def experience_asked(description: str) -> str:
    """The phrase where the posting asks for work experience (e.g. "proven experience"), or "".
    Experience only marked as preferred or desirable doesn't count (see experience_preferred)."""
    for sentence in _sentences(description):
        m = _EXPERIENCE_ASKED.search(sentence)
        if m and not _EXPERIENCE_FINE.search(sentence) and not _PREFERRED.search(sentence):
            return re.sub(r"\s+", " ", m.group(0))
    return ""


def experience_preferred(description: str) -> str:
    """A short note when the ad would like experience but doesn't require it, e.g.
    "2+ years preferred" or "relevant experience preferred"; "" otherwise."""
    years = years_preferred(description)
    if years:
        return f"{years}+ years preferred"
    for sentence in _sentences(description):
        m = _EXPERIENCE_ASKED.search(sentence)
        if m and not _EXPERIENCE_FINE.search(sentence) and _PREFERRED.search(sentence):
            return re.sub(r"\s+", " ", m.group(0)) + " preferred"
    return ""


def is_remote(location: str, title: str = "") -> bool:
    return bool(re.search(r"\b(?:remote|work from home|wfh|anywhere)\b", f"{location} {title}", re.I))


# Where a job is, for the country focus (config.yaml: country_focus). Cities are listed because
# job sites often give only the city ("London Area", "Dublin 2").
_COUNTRY_WORDS = {
    "United Kingdom": r"united kingdom|\bu\.?k\.?\b|great britain|england|scotland|wales|northern ireland|london|"
                      r"manchester|birmingham|edinburgh|glasgow|leeds|bristol|cardiff|belfast|reading|cambridge|"
                      r"oxford|liverpool|sheffield|nottingham|newcastle|leicester|coventry|bournemouth|norwich|"
                      r"chester|milton keynes|basingstoke|guildford|aberdeen|swindon",
    "Ireland": r"ireland|dublin|cork|galway|limerick|kilkenny|waterford",
    "Netherlands": r"netherlands|holland|amsterdam|rotterdam|utrecht|the hague|den haag|eindhoven|leiden|haarlem|amstelveen",
    "Germany": r"germany|deutschland|frankfurt|berlin|munich|m[uü]nchen|hamburg|d[uü]sseldorf|cologne|k[oö]ln|"
               r"stuttgart|bonn|wiesbaden|mainz|hannover|leipzig|nuremberg|n[uü]rnberg|eschborn",
    "Luxembourg": r"luxembourg|luxemburg",
    "Singapore": r"singapore",
    "Hong Kong": r"hong kong|\bhksar\b",
    "France": r"france|paris|la d[eé]fense|lyon",
    "Belgium": r"belgium|belgique|brussels|bruxelles|antwerp",
    "Switzerland": r"switzerland|schweiz|suisse|z[uü]rich|geneva|gen[eè]ve|basel|lugano|zug",
    "Canada": r"canada|toronto|montr[eé]al|vancouver|calgary|ottawa",
    "Australia": r"australia|sydney|melbourne|brisbane|perth|canberra",
    "United States": r"united states|\busa\b|\bu\.s\.|new york|chicago|boston|san francisco|houston|dallas|charlotte|"
                     r"jersey city|greenwich|stamford|miami|atlanta|philadelphia|seattle|los angeles|"
                     r",\s*(?:ny|nj|ca|il|ma|tx|ct|fl|ga|pa|wa|nc|dc)\b",
}
# Checked in this order, so "Northern Ireland" is the UK, not Ireland.
_COUNTRY_RES = [(name, re.compile(rf"(?:{words})", re.I)) for name, words in _COUNTRY_WORDS.items()]


def country_of_job(location: str) -> str:
    """The country a job's location names, from the countries in _COUNTRY_WORDS, or ""."""
    for name, rx in _COUNTRY_RES:
        if rx.search(location or ""):
            return name
    return ""


def country_focus(location: str, focus: dict | None) -> tuple[int, str]:
    """(rank, country) from config.yaml's country_focus: 1 for the first group, 2 for the second...
    Countries in no group, or not recognised, get 9, after every group. Remote jobs count as the
    country they name, if any."""
    country = country_of_job(location)
    groups = list((focus or {}).values())
    for rank, names in enumerate(groups, start=1):
        if country and country in names:
            return rank, country
    return 9, country
