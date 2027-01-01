"""D12: real wording from job ads, with the expected result. Every row marked "was wrong" failed
before the 1 Jan 2027 fixes (see "Scraper problem analysis - 25 Dec 2026", section 9)."""
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml

from jobscraper import filters
from jobscraper.models import Job

ROOT = Path(__file__).resolve().parent.parent
ROLES = yaml.safe_load((ROOT / "roles.yaml").read_text())["roles"]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
matcher = filters.RoleMatcher(ROLES)
WORDS = CFG["senior_title_words"]


@pytest.mark.parametrize("title, matches", [
    ("Advanced Specialist Podiatrist - High Risk MSK", False),   # was wrong (A1)
    ("Clinical Risk Facilitator", False),                          # was wrong
    ("Patient Safety Clinical Risk Analyst", False),               # was wrong
    ("IT Risk Analyst", False),
    ("Cyber Risk Consultant", False),
    ("Liquidity Risk Analyst", True),
    ("Regulatory Capital Analyst", True),
    ("FRTB Analyst", True),
    ("Operational Risk Analyst", True),
    ("Graduate Market Risk Analyst", True),
    ("Credit Risk Analyst", True),
])
def test_role_matching(title, matches):
    assert bool(matcher.match(title)) is matches, title


def test_vague_risk_titles_need_a_financial_employer():
    assert matcher.match("Risk Analyst")                      # plain title: usually financial risk
    assert matcher.match("Risk Analyst - London")
    assert matcher.match("Global Risk Analyst") is None       # an extra word that isn't finance
    assert matcher.match("Global Risk Analyst", target_firm="Barclays")
    assert matcher.match("Risk and Compliance Analyst", company="Revolut")


@pytest.mark.parametrize("title, senior", [
    ("Team Leader Risk", True),                # was wrong (A2)
    ("Credit Analyst 6", True),                # was wrong
    ("Risk Analyst Level 3", True),            # was wrong
    ("Market Risk Analyst V", True),
    ("Graduate Market Risk Analyst", False),
    ("Analyst 2027 Graduate Programme", False),
    ("Leadership Programme Analyst", False),
])
def test_seniority(title, senior):
    assert filters.is_senior(title, WORDS) is senior, title


def test_associate_is_senior_at_banks_outside_programmes():
    assert filters.is_senior("Market Risk Associate", WORDS, target_firm="Barclays")
    assert not filters.is_senior("Graduate Associate Programme", WORDS, target_firm="Barclays")
    assert not filters.is_senior("Valuation Associate", WORDS)  # not a target bank


@pytest.mark.parametrize("title, student", [
    ("2027 Summer Analyst - Markets", True),     # C1
    ("Spring Week - Global Markets", True),
    ("Industrial Placement - Risk", True),
    ("Placement Year Student, Finance", True),
    ("Risk Intern 2028", True),
    ("Off-Cycle Internship, Market Risk", False),
    ("Graduate Programme 2027 - Risk", False),
    ("Graduate Analyst 2028 intake", False),
])
def test_student_only(title, student):
    assert filters.is_student_only(title, CFG["first_student_intake_year"]) is student, title


def test_ad_for_current_students():
    assert filters.ad_students_only("You must be currently enrolled in a degree programme, graduating in 2028.")
    assert not filters.ad_students_only("Open to recent graduates and those finishing their degree.")


@pytest.mark.parametrize("sentence, asked", [
    ("You will have proven experience in market risk management.", True),   # was wrong (A4)
    ("Degree in finance and proven experience in Python.", True),            # was wrong
    ("Internship experience in a bank is a plus.", False),
    ("You will gain hands-on experience across trading desks.", False),
    ("Relevant experience gained through internships or university projects.", False),
    ("No prior experience is required.", False),
])
def test_experience_asked(sentence, asked):
    assert bool(filters.experience_asked(sentence)) is asked, sentence


@pytest.mark.parametrize("sentence, years", [
    ("Minimum two years of experience in credit risk.", 2),     # was wrong (None)
    ("A 4 year degree and 0-2 years experience", None),         # was wrong (4)
    ("3-5 years of relevant experience", 3),
    ("Candidates must be 18 years of age; experience with Excel helps.", None),
])
def test_years_required(sentence, years):
    assert filters.years_required(sentence) == years, sentence


@pytest.mark.parametrize("sentence, verdict", [
    ("If you do not require sponsorship, please indicate so.", "Not stated"),                          # was No (A5)
    ("We do not discriminate and will consider sponsorship for exceptional candidates.", "Maybe"),     # was No
    ("Applicants requiring sponsorship are welcome.", "Yes"),                                          # was Not stated
    ("Sponsorship may be available.", "Maybe"),                                                        # was Not stated
    ("We are unable to sponsor visas for this role.", "No"),
    ("Candidates must not require visa sponsorship now or in the future.", "No"),
    ("Applications from job seekers who require current Skilled Worker sponsorship to work in the UK "
     "are welcome and will be considered alongside all other applications.", "Yes"),
])
def test_sponsorship(sentence, verdict):
    assert filters.sponsorship(sentence)[0] == verdict, sentence


def test_a_no_elsewhere_in_the_ad_still_wins():
    assert filters.sponsorship("Visa support is available for relocations. We cannot sponsor for this role.")[0] == "No"


@pytest.mark.parametrize("sentence, qual", [
    ("Experience with CPA firms' clients", ""),           # was wrong (CPA) (A6)
    ("CFA Level 1 candidates welcome", ""),               # was wrong (CFA)
    ("ACA qualified accountant required", "ACA"),
    ("You must be a CFA charterholder.", "CFA"),
])
def test_qualification(sentence, qual):
    assert filters.qualification_asked(sentence) == qual, sentence


@pytest.mark.parametrize("title, ok", [
    ("Finance Analyst", True),               # A7
    ("Assistant Economist", True),
    ("Pharmaceutical Analyst", False),
    ("Accounts Payable Officer", False),
    ("Children in Care Business Support Assistant", False),
    ("Procurement Administrator", False),
    ("Finance Apprentice Level 3", False),
    ("Information Analyst - internal applicants only", False),
])
def test_government_titles(title, ok):
    assert filters.is_government_target(title) is ok, title


def test_job_boards():
    assert filters.is_job_board("targetjobs UK") and filters.is_job_board("ACCA Careers")   # A8
    assert not filters.is_job_board("Barclays")


@pytest.mark.parametrize("location, country", [
    ("Barcelona, Catalonia, Spain", "Spain"), ("Milan", "Italy"), ("Tokyo, Japan", "Japan"),   # A9
    ("São Paulo, Brazil", "Brazil"), ("Copenhagen", "Denmark"), ("London Area", "United Kingdom"),
])
def test_countries(location, country):
    assert filters.country_of_job(location) == country


@pytest.mark.parametrize("text, pounds", [
    ("Salary: £32,000 - £38,000 per annum", 32000), ("£45k-£55k plus bonus", 45000),     # C2
    ("£150 per day", None), ("A £5,000 sign-on bonus", None),
])
def test_salary(text, pounds):
    assert filters.salary_gbp(text) == pounds


@pytest.mark.parametrize("text, lang", [
    ("Fluent German is required.", "German (fluent)"),        # C4
    ("German is a plus.", ""),
    ("Knowledge of German GAAP is helpful.", ""),
    ("You speak fluent English.", ""),
])
def test_language(text, lang):
    assert filters.language_required(text, spoken=CFG["languages_spoken"]) == lang


@pytest.mark.parametrize("text, closes", [
    ("Closing date: 15 January 2027", date(2027, 1, 15)),       # C5
    ("Applications close on Friday 9th January 2027.", date(2027, 1, 9)),
    ("Deadline 31/01/2027", date(2027, 1, 31)),
    ("Apply by March 3, 2027", date(2027, 3, 3)),
])
def test_closing_date(text, closes):
    assert filters.closing_date(text) == closes


def test_end_to_end_unread_job_waits_for_its_ad():
    """A3: a job whose ad was never read used to pass every check and reach the email."""
    from jobscraper import main
    from jobscraper.sponsor_registers import SponsorRegisters
    regs = SponsorRegisters(data={"UK": ["barclays"], "US": [], "NL": []}, details={}, uk_cos={})
    job = Job("Careers site (Oracle)", "Graduate Market Risk Analyst", "Barclays", "London, UK", "https://x/1",
              posted=date.today(), first_seen=date.today().isoformat())
    main.enrich(job, "", CFG)
    job.employer_sponsor = regs.status(job.company, job.location)
    assert main.rule_broken(job, CFG, matcher, regs) == "ad not read yet"
    assert main.needs_reread({**job.to_dict(), "excluded": "ad not read yet"})
    # Once the ad is read it is judged on what it says.
    ad = ("Join our graduate programme in market risk. You will gain hands-on experience across desks. "
          "Salary £36,000. Visa sponsorship is available. Closing date: "
          f"{(date.today() + timedelta(days=20)).strftime('%d %B %Y')}. ") * 3
    main.enrich(job, ad, CFG)
    assert main.rule_broken(job, CFG, matcher, regs) is None
    assert job.sponsorship == "Yes" and job.salary_min == 36000 and job.closing_date


def test_internships_need_graduate_wording():
    """C1: an internship whose ad doesn't say graduates can apply is left out."""
    from jobscraper import main
    from jobscraper.sponsor_registers import SponsorRegisters
    regs = SponsorRegisters(data={"UK": ["barclays"], "US": [], "NL": []}, details={}, uk_cos={})
    job = Job("LinkedIn", "Off-Cycle Internship, Market Risk", "Barclays", "London, UK", "https://x/1",
              posted=date.today(), first_seen=date.today().isoformat())
    job.employer_sponsor = regs.status(job.company, job.location)
    main.enrich(job, "A six-month internship in our market risk team working on VaR reporting. " * 5, CFG)
    assert main.rule_broken(job, CFG, matcher, regs) == "internship doesn't say graduates can apply"
    main.enrich(job, "A six-month internship in market risk. Recent graduates are welcome to apply. " * 5, CFG)
    assert main.rule_broken(job, CFG, matcher, regs) is None
    main.enrich(job, "You must be currently enrolled at university, returning to your studies in 2028. " * 5, CFG)
    assert main.rule_broken(job, CFG, matcher, regs) == "ad is for current students"
