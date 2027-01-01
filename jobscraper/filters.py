"""Relevance, seniority, location, experience and visa sponsorship checks."""
from __future__ import annotations

import re
from dataclasses import dataclass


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


# A1: "Risk Analyst" shrinks to the single word "risk" once generic words are removed, so any title
# containing "risk" used to match ("Specialist Podiatrist - High Risk MSK"). A bare "risk" match now
# needs a finance word in the title (or a target financial firm as employer), and never counts when
# the title names a non-finance kind of risk.
_FIN_RISK = re.compile(
    r"\b(?:market|credit|liquidity|model|models|counterparty|operational|financial|finance|regulatory|prudential|"
    r"treasury|investment|investments|portfolio|enterprise|traded|trading|capital|frtb|basel|icaap|ilaap|var|"
    r"alm|irrbb|balance\s+sheet|fund|funds|asset|wealth|banking|bank|insurance|solvency|derivatives?|rates|"
    r"commodit(?:y|ies)|quant\w*|valuation|stress|conduct|fraud|lending|payments?|underwriting|aml|kyc|"
    r"financial\s+crime|wholesale|retail\s+credit|private\s+credit|collateral|margin|clearing|esg|climate|cib|"
    r"merchant|transaction|crypto|digital\s+assets|supervision|prudential|insurer|reinsurance|risk\s+control)\b", re.I)
# Employers whose "Risk Analyst" is financial risk: banks, insurers, asset managers, payments and
# market infrastructure firms, and the big audit firms' financial services teams.
_FIN_COMPANY = re.compile(
    r"\b(?:bank\w*|capital|financ\w*|invest\w*|asset|assets|securities|insurance|assurance|reinsurance|credit|"
    r"payments?|pay|fund|funds|wealth|trading|markets|exchange|lending|fintech|morgan|sachs|stanley|barclays|hsbc|"
    r"natwest|lloyds|santander|citi\w*|ubs|nomura|mizuho|bnp|societe\s+generale|deutsche|commerzbank|ing|rabobank|"
    r"abn\s+amro|blackrock|vanguard|fidelity|schroders|aviva|prudential|allianz|axa|zurich|revolut|monzo|wise|"
    r"stripe|klarna|adyen|mollie|visa|mastercard|amex|american\s+express|lseg|nasdaq|moody\w*|fitch|kpmg|deloitte|"
    r"pwc|ey|mazars|bdo|grant\s+thornton|regulat\w*|authority|pension\w*|experian|equifax|transunion|cantor|"
    r"fitzgerald|jefferies|lazard|rothschild|macquarie|broker\w*|brokerage)\b", re.I)


def is_financial_company(company: str) -> bool:
    return bool(_FIN_COMPANY.search(company or ""))
_NON_FIN_RISK = re.compile(
    r"\b(?:clinical|patient|patients|health|healthcare|safety|fire|security|cyber|it|information|infosec|physical|"
    r"safeguarding|medical|nursing|nurse|care|msk|podiatr\w*|pharmac\w*|environmental|flood|construction|"
    r"site|building|child|children|youth|mental|hse|ehs|technology|tech|data\s+protection|privacy)\b", re.I)


def is_financial_risk_title(title: str, target_firm: str = "") -> bool:
    """A title whose only matched word is "risk" counts when it names a finance area, or the employer
    is one of the target financial firms; never when it names a non-finance kind of risk."""
    if _NON_FIN_RISK.search(title or ""):
        return False
    # A plain "Risk Analyst" (nothing but generic words, before any " - London" or "(Contract)") is
    # usually financial risk and stays in; the A3 and experience rules still check the ad.
    head = re.split(r"\s[-–|]\s|\(|,|\|", title or "")[0]
    if {t for t in tokens(head) if t not in GENERIC} == {"risk"}:
        return True
    return bool(_FIN_RISK.search(title or "")) or bool(target_firm)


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

    def match(self, title: str, target_firm: str = "", government: str = "", company: str = "") -> tuple[dict, str] | None:
        """company: the employer's name, used only to tell a financial "Risk Analyst" (at a bank,
        insurer or payments firm) from any other kind (A1)."""
        if government and _GOV_NOT_TARGET.search(title or ""):
            return None  # admin, clinical, IT or procurement roles in the NHS or civil service (A7)
        found = self._match_role(title, target_firm or ("x" if is_financial_company(company) else ""))
        if found:
            return found
        # UK government jobs: analyst, economist, statistician and similar titles only (A7).
        if government and is_government_target(title):
            return GOV_ROLE, "government"
        # Graduate schemes: in a finance area, or at one of the target institutions.
        if self._grad_role and is_graduate_scheme(title) and (target_firm or _GRAD_FINANCE.search(title)):
            return self._grad_role, "graduate scheme"
        # Internships: the title must name one of the risk areas, sectors or finance fields.
        if self._intern_role and is_internship(title) and _INTERN_FIELD.search(title):
            return self._intern_role, "internship"
        return None

    def _match_role(self, title: str, target_firm: str = "") -> tuple[dict, str] | None:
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
            # A rule about risk that names no finance area itself ("Risk Analyst", "Risk Consultant")
            # only counts for a financial kind of risk (A1).
            if "risk" in core and not _FIN_RISK.search(" ".join(core)) and \
                    not is_financial_risk_title(title, target_firm if len(core) == 1 else "x"):
                continue
            return role, kw
        return None


GOV_ROLE = {"id": "GOV", "tier": 2, "category": "Government", "title": "Government Job", "keywords": []}
# A7: NHS Jobs returns ~3,500 results a run, and any title with "business support", "procurement",
# "account" or "data" used to count. Only analytical and finance-specialist titles count now.
_GOV_TITLE = re.compile(
    r"\b(analy[sz]\w*|economi(?:st|sts|c)|statistic\w*|actuar\w*|treasury|invest\w*|fast ?stream|"
    r"quantitative|operational research|research officer|data scien\w*|modell?(?:er|ing|ling)|forecast\w*|"
    r"graduate|risk)\b", re.I)
_GOV_NOT_TARGET = re.compile(
    r"\b(assistant(?!\s+(?:economists?|statisticians?|analysts?|actuar\w*|research\w*))|administrator|admin|apprentice\w*|clerk|payable|receivable|internal|secondment|"
    r"support worker|receptionist|pharmac\w*|clinical|laboratory|lab|biomedical|nurse|nursing|healthcare|"
    r"medical|radiograph\w*|physio\w*|podiatr\w*|psycholog\w*|therap\w*|estates|facilities|catering|"
    r"business support|procurement|buyer|purchas\w*|payroll|cashier|bookkeep\w*|typist|secretary|it|ict|"
    r"service desk|desk|digital|technical|systems?|application\w*|genetic\w*|ecg|configuration|ehr|epr|"
    r"security|support|practitioner|informatics|clinical|health\s+records|coding|coder)\b"
    r"|\bofficer\b(?<!research officer)", re.I)


def is_government_target(title: str) -> bool:
    """An NHS or civil service title worth emailing: analytical or finance-specialist work, not
    admin, clinical, procurement or apprentice roles, and risk only when it's financial risk."""
    t = title or ""
    if not _GOV_TITLE.search(t) or _GOV_NOT_TARGET.search(t):
        return False
    words = set(re.findall(r"[a-z]+", t.lower()))
    if "risk" in words and not is_financial_risk_title(t):
        return False
    if words & {"graduate"} and not _GRAD_FINANCE.search(t) and not (words & {"analyst", "economist", "statistician"}):
        return False
    return True


# Civil Service grades and NHS bands above entry level.
_GOV_SENIOR = re.compile(
    r"\b(band ?(?:7|8 ?[a-d]?|9)|b ?[789]|grade ?[67]|g[67]|scs\d?|seo|deputy director)\b", re.I)


def is_senior_government(title: str) -> bool:
    return bool(_GOV_SENIOR.search(title or ""))


# A2: number grades ("Credit Analyst 6", "Risk Analyst Level 3", "Grade 5") and Roman grades from V
# up ask for years of experience. NHS "Band" numbers are left to is_senior_government (Band 3-6 is junior).
_SENIOR_GRADE = re.compile(
    r"\b(?:level|grade|lvl)\s*[3-9]\b|(?<![£$€\d.,/-])\s[3-9]\s*$|\s(?:v|vi|vii|viii|ix)\s*$", re.I)
# At banks "Associate" is usually the grade above Analyst (about 3 years or an MBA). It stays junior in
# graduate, summer and analyst programmes.
_ASSOCIATE = re.compile(r"\bassociates?\b", re.I)
_ASSOCIATE_JUNIOR = re.compile(
    r"\b(?:graduate|grad|programme|program|scheme|junior|entry|trainee|intern\w*|summer|apprentice\w*|"
    r"analyst\s*/\s*associate|associate\s*/\s*analyst)\b", re.I)


def is_senior(title: str, senior_words: list[str], target_firm: str = "") -> bool:
    """A title asking for several years: a word from config.yaml's senior_title_words, a grade of
    3 or more, or "Associate" at one of the target banks outside a graduate programme."""
    t = " " + " ".join(re.findall(r"[a-z0-9]+", (title or "").lower())) + " "
    if any(f" {w} " in t for w in senior_words):
        return True
    if _SENIOR_GRADE.search((title or "").strip()):
        return True
    return bool(target_firm) and bool(_ASSOCIATE.search(title or "")) and not _ASSOCIATE_JUNIOR.search(title or "")


# C1: programmes for current students. A graduate can't apply for a summer internship, a spring or
# insight week, a placement year or a future-year intake, so these are dropped. Graduate schemes stay.
_STUDENT_ONLY = re.compile(
    r"\bsummer\b|\bspring\s+(?:week|insight|intern\w*|programme|program)|\binsight\s+(?:weeks?|days?|programmes?|programs?|events?)"
    r"|\bplacement\s+(?:year|student)|\bplacement\W+(?:one|1|12)[- ](?:year|month)|\b(?:one|1)[- ]year\s+placement|\bmajors?\b|\bphd\s+intern\w*|\(phd\)|\byear\s+(?:in\s+industry|placement)|\bindustrial\s+placement|\bsandwich\b"
    r"|\bundergraduate\b|\bpenultimate\b|\bworking\s+student\b|\bwerkstudent\w*|\bwork\s+experience\b"
    r"|\bstudent\s+(?:placement|intern\w*|programme|program|job|worker)\b|\bco-?op\b|\bvacation\s+scheme", re.I)
_INTAKE_YEAR = re.compile(r"\b(20[2-4]\d)\b")
# Ad wording that limits the job to people still at university.
_STUDENTS_ONLY_AD = re.compile(
    r"\b(?:must|should|need\s+to|required\s+to)\s+be\s+(?:a\s+)?(?:current(?:ly)?\s+)?(?:enrolled|studying|a\s+student|pursuing)"
    r"|\bcurrently\s+(?:enrolled|pursuing|studying|in\s+(?:your|the)\s+(?:penultimate|final|second|third)\s+year)"
    r"|\b(?:penultimate|pre-final)\s+year\s+(?:students?|of)|\breturning\s+to\s+(?:university|your\s+studies|school)"
    r"|\bexpected\s+(?:graduation|to\s+graduate)\s+(?:date\s+)?(?:in|of|between|by)?\s*(?:\w+\s+)?20(?:2[8-9]|3\d)"
    r"|\bgraduating\s+(?:in|between)\s+(?:\w+\s+)?20(?:2[8-9]|3\d)|\bopen\s+(?:only\s+)?to\s+(?:current\s+)?students\b"
    r"|\bcurrent\s+(?:university\s+)?students\s+only", re.I)


# C1: an internship is kept only when its ad says graduates can apply (most internships need you to
# be a current student, and a graduate can't join them).
_GRADS_WELCOME = re.compile(
    r"\brecent(?:ly)?\s+graduat\w*|\bgraduates?\s+(?:are\s+|is\s+)?(?:also\s+)?(?:welcome|eligible|encouraged|considered)"
    r"|\b(?:have|has)\s+(?:recently\s+)?(?:completed|finished|graduated)|\bgraduated\s+(?:in|within|from|with)"
    r"|\b(?:completed|finished)\s+(?:your|their|a)\s+(?:degree|studies|master|bachelor|msc|ba|bsc)"
    r"|\bpost[- ]?(?:graduate|grad|study|studies|university)\b|\bafter\s+(?:graduation|graduating|your\s+studies)"
    r"|\bno\s+longer\s+(?:a\s+)?(?:student|enrolled)|\b(?:students|undergraduates)\s+(?:or|and|and/or)\s+(?:recent\s+)?graduates"
    r"|\bgraduates?\s+(?:or|and|and/or)\s+students|\bgraduate\s+internship|\bopen\s+to\s+(?:recent\s+)?graduates"
    r"|\b(?:within|in\s+the\s+last)\s+(?:\w+\s+){0,2}(?:years?|months?)\s+of\s+graduat", re.I)


def graduates_welcome(description: str) -> bool:
    return bool(_GRADS_WELCOME.search(description or ""))


def is_student_only(title: str, first_student_year: int | None = None) -> bool:
    """A programme only current students can join (C1): summer, spring or insight programmes,
    placement years, working-student roles, and internships for a future intake year
    (first_student_year or later, from config.yaml)."""
    t = title or ""
    if _STUDENT_ONLY.search(t):
        return True
    if first_student_year and is_internship(t) and not is_graduate_scheme(t):
        return any(int(y) >= first_student_year for y in _INTAKE_YEAR.findall(t))
    return False


def ad_students_only(description: str) -> str:
    """The sentence where an ad limits the job to current students, or ""."""
    m = _STUDENTS_ONLY_AD.search(description or "")
    if not m:
        return ""
    text = description or ""
    return re.sub(r"\s+", " ", text[max(0, m.start() - 40): m.end() + 40]).strip()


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
# A4: number words are turned into digits first, so "two years of experience" is read as 2.
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                 "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20}
_NUMBER_WORD = re.compile(r"\b(" + "|".join(_NUMBER_WORDS) + r")(?=\s*(?:\(\d+\)\s*)?\+?\s*(?:(?:-|to|–)\s*\w+\s*)?(?:years?|yrs?)\b)", re.I)
# Not a request: an age ("18 years of age"), a contract or course length ("2 year programme",
# "a 4 year degree"). Checked on the words right after the figure.
_NOT_ASKED = re.compile(
    r"^\s*\+?\s*(?:-\s*)?(?:years?|yrs?)\s*(?:-|\s)?\s*(?:old|of\s+age|(?:long\s+)?(?:fixed[- ]term\s+)?(?:programme|program|contract|scheme|"
    r"rotation|degree|course|study|studies|bachelor\w*|undergraduate|university|master\w*|phd|apprenticeship|"
    r"placement|internship|term|fixed|secondment|rotational|journey|graduate\s+(?:programme|program|scheme)))", re.I)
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


def _digits(sentence: str) -> str:
    return _NUMBER_WORD.sub(lambda m: str(_NUMBER_WORDS[m.group(1).lower()]), sentence)


def _year_mentions(description: str) -> list[tuple[int, bool]]:
    """Every 'N years (of) experience' the ad asks of the applicant: (N, only preferred?)."""
    found = []
    for sentence in _sentences(description):
        sentence = _digits(sentence)
        for m in _YEARS.finditer(sentence):
            n = int(m.group(1))
            window = sentence[max(0, m.start() - 60): m.end() + 60]
            # What the figure measures: "4 year degree" is a course length, not experience.
            after_number = sentence[m.start() + len(m.group(1)): m.end() + 40]
            if not 1 <= n <= 20 or not _EXPERIENCE.search(window) or _NOT_ASKED.search(after_number) \
                    or re.match(r"\s*years?\s+of\s+age", sentence[m.end() - 5: m.end() + 10] or "", re.I):
                continue
            # "a 4 year degree and 0-2 years experience": the figure only counts when "experience"
            # isn't closer to another years figure.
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


# A5: sponsorship is judged sentence by sentence. Each sentence is labelled yes, no or maybe, and a
# "yes" in the same sentence as a "no" makes it "maybe" ("we do not discriminate and will consider
# sponsorship"). A question to the applicant ("if you do not require sponsorship, please indicate")
# is not a policy and is skipped.
_NOT_REQ = r"(?:(?!requir|need|and\b|but\b|or\b|discriminat)\w+\s+)"
_NO_SPONSOR = [
    r"(?:no|not|n't|unable to|cannot|can ?not|will not|won't|do not|does not|don't|doesn't|are not able to|is not able to|aren't able to)"
    r"\s+" + _NOT_REQ + r"{0,4}(?:offer|provide|support|sponsor|consider)\w*\s+(?:\w+\s+){0,3}(?:visa|sponsor|work permit)",
    r"(?:visa |immigration |work )?sponsorship (?:is |will )?(?:not|unavailable|isn't)",
    r"not (?:be )?(?:able|eligible) (?:to|for) (?:\w+\s+){0,3}sponsor",
    r"without (?:the )?(?:need for |requiring |requirement for |needing )?(?:\w+\s+){0,2}sponsorship",
    r"must (?:already )?(?:have|hold|possess) (?:the |a |full |valid |existing |current )*(?:right|authori[sz]ation|eligibility|permission) to work",
    r"(?:only|unable to) consider (?:\w+\s+){0,4}(?:right to work|work authori[sz]ation|citizens)",
    r"(?:us|u\.s\.) citizenship (?:is )?required",
    r"no (?:visa )?sponsorship",
    r"(?:cannot|can ?not|unable to|will not|won't|do not|does not|don't|doesn't|are not able to|not able to|is not able to)\s+"
    + _NOT_REQ + r"{0,2}sponsor",
    r"sponsorship (?:is )?not (?:available|offered|provided|possible)",
    r"(?:must|should|will) not (?:now or in the future |currently |now |in the future )*require (?:\w+\s+){0,3}sponsor",
    r"(?:now or in the future|now or at any point in the future)[^.]{0,40}(?:not|n't) (?:\w+\s+){0,2}(?:require|need)",
    r"not (?:\w+\s+){0,2}(?:require|need) (?:\w+\s+){0,3}sponsorship (?:now or in the future|now or at any)",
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
    r"(?:requir|need)\w* (?:\w+\s+){0,4}sponsorship (?:\w+\s+){0,6}(?:are |is )?welcome",
    r"(?:candidates|applicants|those|people) (?:who )?(?:requir|need)\w* (?:\w+\s+){0,3}sponsorship (?:\w+\s+){0,3}(?:are |is )?(?:welcome|encouraged|considered|eligible)",
]
_MAYBE_SPONSOR = [
    r"sponsorship (?:\w+\s+){0,2}(?:may|might|could) be",
    r"(?:may|might|could) (?:be able to )?(?:\w+\s+){0,1}(?:offer |provide |consider )?(?:visa )?sponsor",
    r"case[- ]by[- ]case",
    r"sponsorship (?:\w+\s+){0,3}(?:exceptional|outstanding) candidates",
]
_QUESTION_TO_APPLICANT = re.compile(
    r"^\s*(?:if|whether|do you|will you|are you|please (?:indicate|confirm|state|tell|let)|indicate)\b"
    r"|\bplease (?:indicate|confirm|state|let us know|tell us|answer)\b|\?\s*$", re.I)


def sponsorship(description: str) -> tuple[str, str]:
    """Returns ("Yes" | "No" | "Maybe" | "Not stated", the sentence that decided it).
    A sentence that says no decides it; then one that says yes; then one that says maybe."""
    verdicts: list[tuple[str, str]] = []
    for raw in _sentences(description or ""):
        s = re.sub(r"\s+", " ", raw.lower()).strip()
        if "sponsor" not in s and "visa" not in s and "right to work" not in s and "work permit" not in s \
                and "authoriz" not in s and "authoris" not in s and "citizen" not in s:
            continue
        if _QUESTION_TO_APPLICANT.search(s) and not re.search(r"\b(?:unable|cannot|can ?not|will not|won't|no)\b", s):
            continue  # a question on the form, not the employer's policy
        no_spans = [m.span() for p in _NO_SPONSOR for m in re.finditer(p, s)]
        no = bool(no_spans)
        rest = s
        for a, b in no_spans:  # "unable to sponsor" is not a "yes" because it contains "able to sponsor"
            rest = rest[:a] + " " * (b - a) + rest[b:]
        yes = any(re.search(p, rest) for p in _YES_SPONSOR)
        maybe = any(re.search(p, s) for p in _MAYBE_SPONSOR)
        if no and (yes or maybe):
            verdicts.append(("Maybe", s))
        elif no:
            verdicts.append(("No", s))
        elif maybe:
            verdicts.append(("Maybe", s))
        elif yes:
            verdicts.append(("Yes", s))
    for wanted in ("No", "Yes", "Maybe"):
        for verdict, s in verdicts:
            if verdict == wanted:
                return verdict, s[:240]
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


# A6: a qualification counts as asked only next to "required", "must", "qualified", "charterholder"
# or "member of". "CFA Level 1 candidates welcome", "progress towards the CFA is a plus" and
# "experience with CPA firms" don't drop the job; the first two are shown as a note.
_QUAL_REQUIRED = re.compile(
    r"\b(?:required|requirement|must|essential|mandatory|necessary|qualified|charter\s*holder|charterholder|"
    r"chartered|member(?:ship)?\s+of|hold(?:s|ing)?\s+(?:a|an|the|full)?|fully|certified|designation|licen[cs]ed|"
    r"you\s+(?:are|will\s+be)\s+an?)\b", re.I)
_QUAL_FINE = re.compile(
    r"\blevel\s*(?:i{1,3}|[123])\b|\bworking\s+towards?\b|\bprogress\w*\s+(?:towards?|in|with)\b|"
    r"\ba\s+plus\b|\bpreferred\b|\bpreferabl[ey]\b|\bdesirable\b|\badvantage\w*\b|\bbeneficial\b|\bnice\s+to\s+have\b|"
    r"\bstudy(?:ing)?\b|\bpursu\w+\b|\benrolled\b|\bideally\b|\bbonus\b|\binterest\s+in\b|\bor\s+equivalent\s+experience\b", re.I)
_NOT_A_QUALIFICATION = re.compile(r"\b(?:CPA|accountancy|accounting)\s+(?:firms?|practices?|clients?)\b|\bBig\s*4\b", re.I)
_CHARTER_WORDING = re.compile(
    r"(?i:\bcharterholder|\bchartered\s+(?:accountant|financial\s+analyst|certified|management)|\bqualified\s+(?:accountant|actuary)"
    r"|\bfellow(?:ship)?\s+of\s+the)")


def _qualification_mentions(text: str):
    """(qualification, sentence, asked?) for each mention outside training offers."""
    for sentence in re.split(r"(?<=[.;!?•·▪●])\s+|\s[-*]\s|\n", text or ""):
        cleaned = _NOT_A_QUALIFICATION.sub(" ", sentence)
        m = _QUALIFICATION.search(cleaned)
        if not m or _QUAL_TRAINING.search(cleaned):
            continue
        around = cleaned[max(0, m.start() - 60): m.end() + 60]
        fine = bool(_QUAL_FINE.search(around)) or \
            bool(re.match(r"\s*(?:level\s*\w+\s+)?(?:exam\s+)?candidates?\b", cleaned[m.end():], re.I))
        asked = not fine and (bool(_QUAL_REQUIRED.search(around)) or bool(_CHARTER_WORDING.search(m.group(0))))
        yield re.sub(r"\s+", " ", m.group(0)), sentence, asked


def qualification_asked(description: str, title: str = "") -> str:
    """The professional qualification the posting requires (e.g. "CFA"), or "" if none.
    Mentions where the employer offers to train you, or only prefers it, don't count."""
    m = _QUALIFICATION.search(title or "")
    if m and not _QUAL_FINE.search(title or "") and not _GRAD_SCHEME.search(title or "") \
            and not re.search(r"\btrainee\b|\bstudent\b", title or "", re.I):
        return m.group(0)
    for qual, _, asked in _qualification_mentions(description):
        if asked:
            return qual
    return ""


def qualification_note(description: str) -> str:
    """A short note when the ad mentions a qualification it doesn't require ("CFA Level 1
    candidates welcome", "FRM a plus"): e.g. "CFA (a plus, not required)"; "" otherwise."""
    for qual, _, asked in _qualification_mentions(description):
        if not asked:
            return f"{qual} (mentioned, not required)"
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
# A4: not a request for experience when one of these sits right next to "experience" (within about
# four words): what the job offers ("you will gain experience"), or experience a fresher already has
# ("internship experience"). A harmless word elsewhere in the sentence ("degree", "you will") no
# longer hides a real request.
_EXPERIENCE_FINE = re.compile(
    r"\b(?:intern(?:ship)?s?|placements?|summer|academic|coursework|university|degree|studies|projects?|"
    r"no\s+(?:prior\s+|previous\s+)?|not\s+(?:required|necessary|essential|needed)|don'?t\s+need|do\s+not\s+need|need\s+not|"
    r"gain|gaining|get|getting|build|building|develop|developing|offer|offers|offering|provide|give|learn|learning|"
    r"exposure|candidate|customer|user|client|employee|hands-on\s+training|broaden|acquire|obtain|"
    r"without|regardless|equivalent|seeking|combination|education)\b",
    re.I,
)
_EXPERIENCE_WORD = re.compile(r"\bexperience[ds]?\b", re.I)
# A sentence about what the job gives you ("we provide unparalleled hands-on experience", "pay depends on
# relevant experience") is not a request, unless it also says what you must have.
_OFFER_CUE = re.compile(
    r"\b(?:we\s+offer|what\s+we\s+offer|combine\w*\s+this|"
    r"provid\w*\s+(?:you|students|interns|rising|our\s+(?:interns|analysts|graduates|summer)|an?\s+(?:authentic|unique|hands-on|structured|real)|"
    r"with|hands-on|unparalleled|invaluable)|giving\s+you|give\s+you|"
    r"pairing|opportunit(?:y|ies)\s+to|you(?:'ll|\s+will)\s+(?:gain|get|build|develop|receive|learn)|on-the-job|"
    r"pay\s+offered|compensation|salary|pay\s+range|depend\w*\s+on|factors?\s+(?:including|such\s+as)|invests?\s+in|"
    r"unparalleled|unrivall?ed|invaluable|world-class|structured\s+(?:training|learning|programme))", re.I)
_REQUIREMENT_CUE = re.compile(
    r"\b(?:required|requirements?|must|minimum|essential|mandatory|you\s+(?:will\s+|should\s+)?(?:have|bring|possess)|"
    r"candidates?\s+(?:will\s+|should\s+)?(?:have|bring)|we\s+(?:are\s+)?look(?:ing)?\s+for|ideal\s+candidate)\b", re.I)
_LOW_YEARS = re.compile(r"\b(?:0|1)\s*(?:\+\s*)?(?:(?:-|to|–)\s*[1-3]\s*)?(?:years?|yrs?)\b|\bone\s+year\b", re.I)


def _experience_is_fine(sentence: str, m: re.Match) -> bool:
    """True when the words right around "experience" in the match show it isn't a request."""
    w = _EXPERIENCE_WORD.search(sentence, m.start(), m.end() + 1) or _EXPERIENCE_WORD.search(sentence, m.start())
    if not w:
        return False
    before = " ".join(sentence[:w.start()].split()[-4:])
    after = " ".join(sentence[w.end():].split()[:5])
    if _EXPERIENCE_FINE.search(before):
        return True
    if _OFFER_CUE.search(sentence) and not _REQUIREMENT_CUE.search(sentence):
        return True
    if _LOW_YEARS.search(sentence):
        return True  # "0-2 years" or "1 year of experience": the years rule decides (max_years_experience)
    return bool(re.match(r"\s*(?:is\s+|are\s+)?(?:not\s+(?:required|necessary|essential|needed)|required:\s*none|"
                         r"(?:in|from|through|during)\s+(?:an?\s+)?(?:internships?|placements?|university|studies|"
                         r"academic|your\s+(?:degree|studies)|projects?|coursework|summer)|(?:gained|acquired|obtained)\s+(?:through|from|during|in|via|at))", after, re.I))


def experience_asked(description: str) -> str:
    """The phrase where the posting asks for work experience (e.g. "proven experience"), or "".
    Experience only marked as preferred or desirable doesn't count (see experience_preferred)."""
    for sentence in _sentences(description):
        for m in _EXPERIENCE_ASKED.finditer(sentence):
            if not _experience_is_fine(sentence, m) and not _PREFERRED.search(sentence):
                return re.sub(r"\s+", " ", m.group(0))
    return ""


def experience_preferred(description: str) -> str:
    """A short note when the ad would like experience but doesn't require it, e.g.
    "2+ years preferred" or "relevant experience preferred"; "" otherwise."""
    years = years_preferred(description)
    if years:
        return f"{years}+ years preferred"
    for sentence in _sentences(description):
        for m in _EXPERIENCE_ASKED.finditer(sentence):
            if not _experience_is_fine(sentence, m) and _PREFERRED.search(sentence):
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
    # A9: more countries and their main cities, so jobs there get a country (and a sponsor-unknown
    # label where no public register exists) instead of none.
    "Spain": r"spain|espa[nñ]a|madrid|barcelona|valencia|seville|sevilla|bilbao|m[aá]laga",
    "Italy": r"italy|italia|milan|milano|rome|roma|turin|torino|florence|bologna|naples",
    "Portugal": r"portugal|lisbon|lisboa|porto",
    "Austria": r"austria|[oö]sterreich|vienna|wien|salzburg|graz|linz",
    "Sweden": r"sweden|sverige|stockholm|gothenburg|g[oö]teborg|malm[oö]",
    "Denmark": r"denmark|danmark|copenhagen|k[oø]benhavn|aarhus",
    "Norway": r"norway|norge|oslo|bergen|stavanger",
    "Finland": r"finland|suomi|helsinki|espoo",
    "Poland": r"poland|polska|warsaw|warszawa|krak[oó]w|krakow|wroc[lł]aw|gda[nń]sk|pozna[nń]|[lł][oó]d[zź]|katowice",
    "Czechia": r"czechia|czech republic|prague|praha|brno",
    "Hungary": r"hungary|budapest",
    "Romania": r"romania|bucharest|bucure[sș]ti|cluj",
    "Bulgaria": r"bulgaria|sofia",
    "Greece": r"greece|athens",
    "Cyprus": r"cyprus|limassol|nicosia",
    "Malta": r"malta|valletta|sliema|st\.? julian",
    "Monaco": r"monaco",
    "Estonia": r"estonia|tallinn",
    "Latvia": r"latvia|riga",
    "Lithuania": r"lithuania|vilnius",
    "Slovakia": r"slovakia|bratislava",
    "Croatia": r"croatia|zagreb",
    "Serbia": r"serbia|belgrade",
    "Turkey": r"t[uü]rkiye|turkey|istanbul|ankara",
    "Japan": r"japan|tokyo|osaka|yokohama",
    "China": r"china|shanghai|beijing|shenzhen|guangzhou|hangzhou",
    "Taiwan": r"taiwan|taipei",
    "South Korea": r"south korea|korea|seoul",
    "Malaysia": r"malaysia|kuala lumpur",
    "Indonesia": r"indonesia|jakarta",
    "Thailand": r"thailand|bangkok",
    "Vietnam": r"vietnam|viet nam|hanoi|ho chi minh",
    "Philippines": r"philippines|manila|taguig|makati",
    "New Zealand": r"new zealand|auckland|wellington",
    "South Africa": r"south africa|johannesburg|cape town|sandton|durban",
    "Brazil": r"brazil|brasil|s[aã]o paulo|rio de janeiro",
    "Mexico": r"mexico|m[eé]xico|monterrey|guadalajara",
    "Argentina": r"argentina|buenos aires",
    "Chile": r"chile|santiago",
    "Colombia": r"colombia|bogot[aá]|medell[ií]n",
    "India": r"india|bengaluru|bangalore|mumbai|pune|hyderabad|chennai|gurugram|gurgaon|noida|delhi",
    "United Arab Emirates": r"united arab emirates|\buae\b|dubai|abu dhabi",
    "Saudi Arabia": r"saudi arabia|riyadh|jeddah",
    "Qatar": r"qatar|doha",
    "Israel": r"israel|tel aviv",
    "Nigeria": r"nigeria|lagos",
    "Kenya": r"kenya|nairobi",
    "Egypt": r"egypt|cairo",
    "Pakistan": r"pakistan|karachi|lahore",
    "United States": r"united states|\busa\b|\bu\.s\.|new york|chicago|boston|san francisco|houston|dallas|charlotte|"
                     r"jersey city|greenwich|stamford|miami|atlanta|philadelphia|seattle|los angeles|"
                     r",\s*(?:ny|nj|ca|il|ma|tx|ct|fl|ga|pa|wa|nc|dc)\b",
}
# Checked in this order, so "Northern Ireland" is the UK, not Ireland.
_COUNTRY_RES = [(name, re.compile(rf"(?<![a-z])(?:{words})(?![a-z])", re.I)) for name, words in _COUNTRY_WORDS.items()]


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


# ---------------------------------------------------------------------------------------------
# A8: job boards listed as the employer. The sponsor lookup and target-firm match would run on the
# board's name, so the sponsor status becomes "Unknown (job board)" instead.
_JOB_BOARDS = {
    "targetjobs", "targetjobs uk", "acca careers", "gradcracker", "bright network", "prospects", "milkround",
    "efinancialcareers", "indeed", "glassdoor", "reed", "reed co uk", "totaljobs", "cv library", "cwjobs",
    "jobs ac uk", "guardian jobs", "the guardian jobs", "grb", "graduate recruitment bureau", "rate my placement",
    "ratemyplacement", "student ladder", "the student room", "handshake", "wayup", "ziprecruiter", "monster",
    "jobsite", "simplyhired", "adzuna", "jooble", "talent com", "jobrapido", "careerjet", "lensa", "jobgether",
    "dice", "builtin", "built in", "welcome to the jungle", "otta", "cord", "hired", "wellfound", "angellist",
    "jobs in the city", "city jobs", "financial times jobs", "ft jobs", "icaew jobs", "cimago", "accountancy age jobs",
    "nhs jobs", "civil service jobs", "find a job", "linkedin", "jobleads", "jobs for humanity", "hackajob",
}


def is_job_board(company: str) -> bool:
    c = re.sub(r"[^a-z0-9 ]+", " ", (company or "").lower())
    c = re.sub(r"\s+", " ", c).strip()
    return c in _JOB_BOARDS or any(c.startswith(b + " ") for b in _JOB_BOARDS if len(b) > 5)


# C2: salary. Skilled Worker sponsorship needs the role to pay at least the new-entrant minimum
# (config.yaml: skilled_worker_new_entrant_min). The lowest yearly £ figure in the ad is used.
_SALARY = re.compile(
    r"£\s?(\d{2,3})(?:[,.\s]?(\d{3}))?\s*(k\b)?(?:\s*(?:-|–|to)\s*£?\s?(\d{2,3})(?:[,.\s]?(\d{3}))?\s*(k\b)?)?"
    r"(?P<per>\s*(?:per|an|a|/|p\.?)\s*(?:hour|hr|day|week|month|annum|year|yr|a\.?))?", re.I)


def salary_gbp(text: str) -> int | None:
    """The lowest yearly pound figure in the ad (e.g. 32000 for "£32,000 - £38,000"), or None.
    Hourly, daily and monthly rates, and figures outside £10k to £500k, are ignored."""
    vals = []
    for m in _SALARY.finditer(text or ""):
        per = (m.group("per") or "").lower()
        if any(w in per for w in ("hour", "hr", "day", "week", "month")):
            continue
        context = (text or "")[max(0, m.start() - 40): m.start()].lower()
        if re.search(r"bonus|allowance|relocation|benefit|pension|sign-?on|car\b|fees?|budget|revenue|fund|aum|turnover|raised", context):
            continue
        for whole, thousands, k in ((m.group(1), m.group(2), m.group(3)), (m.group(4), m.group(5), m.group(6))):
            if not whole:
                continue
            if thousands:
                n = int(whole + thousands)
            elif k or (m.group(6) and whole == m.group(1)):
                n = int(whole) * 1000
            else:
                continue
            if 10_000 <= n <= 500_000:
                vals.append(n)
    return min(vals) if vals else None


# C4: language requirements. A job asking for fluency in a language you don't speak is dropped;
# a title tag like "(m/w/d)" or "(German speaker)" is flagged.
_LANGUAGES = ("german|french|dutch|flemish|italian|spanish|portuguese|polish|czech|slovak|hungarian|romanian|"
              "bulgarian|greek|turkish|russian|ukrainian|swedish|danish|norwegian|finnish|icelandic|japanese|"
              "mandarin|cantonese|chinese|korean|thai|vietnamese|indonesian|bahasa|malay|tagalog|arabic|hebrew|"
              "hindi|urdu|bengali|tamil|telugu|kannada|marathi|gujarati|punjabi|luxembourgish|croatian|serbian|"
              "slovenian|estonian|latvian|lithuanian")
_LANG_REQUIRED = re.compile(
    rf"\b(?:fluen(?:t|cy)|native|mother[- ]tongue|business[- ]level|business[- ]fluent|professional(?:\s+working)?\s+proficiency|"
    rf"proficien(?:t|cy)|excellent|strong|full(?:\s+professional)?|c1|c2|bilingual|written\s+and\s+(?:spoken|verbal)|"
    rf"spoken\s+and\s+written|speak(?:s|ing)?)\s+(?:(?:command|knowledge|skills?)\s+(?:of|in)\s+)?(?:in\s+)?(?:\w+\s+(?:and|or|&)\s+)?"
    rf"(?:the\s+)?({_LANGUAGES})\b(?!\s+(?:gaap|markets?|regulat\w*|law|legal|tax|banks?|banking|clients?|entit\w+|"
    rf"subsidiar\w*|speaking\s+countries|offices?|wall|equities|economy|government|companies|corporates?|sovereign|pension))"
    rf"|\b({_LANGUAGES})\s+(?:\(?(?:c1|c2)\)?|language)?\s*(?:\w+\s+){{0,3}}(?:is\s+)?(?:required|essential|mandatory|a\s+must|needed)\b"
    rf"|\b({_LANGUAGES})[- ]speak(?:ing|er|ers)\b", re.I)
_LANG_TITLE_TAG = re.compile(rf"\((?:m/w/d|w/m/d|m/f/d|f/m/d|m/w/x|h/f|f/h|m/v|v/m|m/f/x)\)|\bm/w/d\b|\bf/h\b|\bh/f\b|\b(?:{_LANGUAGES})\b", re.I)
_GERMAN_AD = re.compile(r"\b(?:und|wir|sie|für|mit|ihre|eine|der|die|das|bei|unser|aufgaben|kenntnisse)\b", re.I)
_FRENCH_AD = re.compile(r"\b(?:et|nous|vous|pour|avec|les|des|une|votre|notre|poste|missions|compétences)\b", re.I)
_DUTCH_AD = re.compile(r"\b(?:en|wij|jij|voor|met|een|het|van|onze|functie|werkzaamheden|ervaring)\b", re.I)


def language_required(description: str, title: str = "", spoken: list[str] | None = None) -> str:
    """A language the job requires that isn't in `spoken` (config.yaml: languages_spoken),
    e.g. "German (fluent)" or "French (ad written in French)"; "" otherwise. Preferred
    languages ("German is a plus") don't count."""
    ok = {s.lower() for s in (spoken or ["English"])}
    text = description or ""
    words = re.findall(r"[a-zà-ÿ]+", text[:3000].lower())
    if len(words) > 80:
        for name, rx in (("German", _GERMAN_AD), ("French", _FRENCH_AD), ("Dutch", _DUTCH_AD)):
            hits = len(rx.findall(" ".join(words)))
            if name.lower() not in ok and hits / len(words) > 0.12:
                return f"{name} (ad written in {name})"
    for sentence in _sentences(text):
        for m in _LANG_REQUIRED.finditer(sentence):
            lang = next(g for g in m.groups() if g).title()
            if lang.lower() in ok or _PREFERRED.search(sentence):
                continue
            return f"{lang} (fluent)"
    m = re.search(rf"\b({_LANGUAGES})[- ]speak(?:ing|er|ers)\b|\(({_LANGUAGES})\)", title or "", re.I)
    if m:
        lang = (m.group(1) or m.group(2)).title()
        if lang.lower() not in ok:
            return f"{lang} (in the title)"
    return ""


def language_flag(title: str) -> str:
    """A title tag that often means the local language is needed ("(m/w/d)"), for the notes."""
    m = _LANG_TITLE_TAG.search(title or "")
    return f"title says {m.group(0)}" if m else ""


# C5: closing dates, so graduate schemes are judged by when they close, not when they were posted.
_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], start=1)}
_MONTHS.update({k[:3]: v for k, v in list(_MONTHS.items())})
_MONTHS["sept"] = 9
_CLOSING_CUE = re.compile(
    r"\b(?:closing\s+date|closes?(?:\s+on)?|application\s+deadline|deadline(?:\s+for\s+applications)?|apply\s+by|"
    r"applications?\s+(?:close|must\s+be\s+(?:received|submitted))(?:\s+(?:on|by))?|open\s+until|last\s+date\s+to\s+apply)\b"
    r"\s*(?:is|:|-|on|by)?\s*", re.I)
_DATE_DMY = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-z]{3,9})\.?,?\s+(20\d\d)", re.I)
_DATE_MDY = re.compile(r"([a-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)", re.I)
_DATE_NUM = re.compile(r"(\d{1,2})[/.](\d{1,2})[/.](20\d\d)")
_DATE_ISO = re.compile(r"(20\d\d)-(\d{2})-(\d{2})")


def closing_date(description: str):
    """The closing date the ad gives ("Closing date: 15 January 2027"), or None."""
    from datetime import date as _date
    for cue in _CLOSING_CUE.finditer(description or ""):
        tail = (description or "")[cue.end(): cue.end() + 40]
        tail = re.sub(r"^(?:\w+day,?\s+)", "", tail.strip(), flags=re.I)
        try:
            if m := _DATE_ISO.match(tail):
                return _date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if m := _DATE_DMY.match(tail):
                mon = _MONTHS.get(m.group(2).lower())
                if mon:
                    return _date(int(m.group(3)), mon, int(m.group(1)))
            if m := _DATE_MDY.match(tail):
                mon = _MONTHS.get(m.group(1).lower())
                if mon:
                    return _date(int(m.group(3)), mon, int(m.group(2)))
            if m := _DATE_NUM.match(tail):  # UK order: day/month/year
                return _date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            continue
    return None
