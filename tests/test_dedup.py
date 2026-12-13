from datetime import date, timedelta

from openpyxl import load_workbook

from jobscraper import dedup
from jobscraper.dedup import Listing, SeenStore, collapse, normalize_url, only_new, same_listing
from jobscraper.excel import write_workbook
from jobscraper.mailer import build_email
from jobscraper.models import Job

TODAY = date.today()


def job(title="Market Risk Analyst", company="Barclays", location="London, England, United Kingdom",
        url="https://www.linkedin.com/jobs/view/4406717649", source="LinkedIn", **kw):
    return Job(source, title, company, location, url, posted=kw.pop("posted", TODAY), sources=[source], **kw)


def same(a, b):
    return same_listing(Listing.of(a), Listing.of(b))


def test_urls_lose_tracking_parameters():
    assert normalize_url("https://uk.linkedin.com/jobs/view/market-risk-analyst-at-barclays-4406717649?refId=x&trk=y") \
        == normalize_url("https://www.linkedin.com/jobs/view/4406717649/")
    assert normalize_url("https://careers.acme.com/job/123/?utm_source=li&utm_medium=x&gh_src=1") \
        == normalize_url("https://careers.acme.com/job/123")
    assert normalize_url("https://uk.indeed.com/viewjob?jk=ddda341a7cc94927&from=serp") \
        == normalize_url("https://www.indeed.com/viewjob?jk=ddda341a7cc94927")
    # Parameters that pick the job are kept.
    assert normalize_url("https://x.com/apply?jobId=1") != normalize_url("https://x.com/apply?jobId=2")


def test_exact_duplicates():
    a = job()
    assert same(a, job(url="https://uk.linkedin.com/jobs/view/4406717649?trk=public_jobs"))      # link
    assert same(a, job(title="Credit Analyst", url="https://www.linkedin.com/jobs/view/4406717649"))  # ID
    assert same(a, job(url="https://www.efinancialcareers.com/jobs-UK-London-x.id25000509", source="eFC"))


def test_near_duplicates():
    a = job("Senior Quant Analyst - Market Risk", url="https://a/1")
    for title in ["Sr. Quant Analyst, Market Risk", "SENIOR QUANTITATIVE ANALYST – MARKET RISK",
                  "Senior Quant Analyst (Market Risk) (m/f/d)", "Market Risk Senior Quant Analyst",
                  "Senior Quant Analyst - Market Risk - London"]:
        assert same(a, job(title, url="https://b/2", source="eFinancialCareers")), title
    # Date posted and company spelling don't matter; a less precise location of the same place doesn't either.
    assert same(a, job("Senior Quant Analyst - Market Risk", "Barclays PLC", "London",
                       url="https://c/3", posted=TODAY - timedelta(days=4)))
    assert same(a, job("Senior Quant Analyst - Market Risk", location="United Kingdom", url="https://c/4"))


def test_genuinely_different_listings_are_kept():
    a = job("Quant Analyst", url="https://a/1")
    assert not same(a, job("Quant Analyst", company="HSBC", url="https://b/1"))                 # company
    assert not same(a, job("Quant Analyst", location="New York, NY", url="https://b/3"))        # country
    assert not same(a, job("Senior Quant Analyst", url="https://b/4"))                          # seniority
    assert not same(a, job("Quant Analyst II", url="https://b/5"))
    assert not same(a, job("Quant Analyst Internship", url="https://b/6"))                      # employment type
    assert not same(a, job("Quant Analyst (12 month contract)", url="https://b/7"))
    assert not same(a, job("Quant Analyst", url="https://b/8", posted=TODAY - timedelta(days=200)))  # reposted
    assert not same(a, job("Quant Analyst, Credit Risk", url="https://b/9"))                    # different role
    assert not same(job("Debt Capital Markets Placement Analyst 2027", url="https://a/1"),
                    job("Equity Capital Markets Placement Analyst 2027", url="https://a/2"))
    assert not same(job("Graduate Programme 2026", url="https://a/1"), job("Graduate Programme 2027", url="https://a/2"))


def test_collapse_keeps_the_most_complete_copy():
    sparse = job("Quant Analyst", url="https://www.linkedin.com/jobs/view/123456789", posted=None)
    full = job("Quant Analyst", "Barclays PLC", "London, UK", url="https://www.efinancialcareers.com/x.id25000509",
               source="eFinancialCareers", apply_url="https://barclays.wd3.myworkdayjobs.com/job/Quant_R123",
               description="A long description")
    other = job("Quant Analyst", company="HSBC", url="https://x/9")
    out = collapse([sparse, full, other])
    assert len(out) == 2
    assert out[0] is full and set(full.sources) == {"LinkedIn", "eFinancialCareers"}


def test_seen_store_across_runs(tmp_path):
    path = tmp_path / "seen.json"
    run1 = [job("Quant Analyst", url="https://www.linkedin.com/jobs/view/123456789"), job("Risk Analyst", "HSBC")]
    seen = SeenStore(path)
    new, repeats = only_new(run1, seen)
    assert len(new) == 2 and repeats == 0
    for j in new:
        seen.add(j)
    seen.save()

    seen = SeenStore(path)  # next run
    run2 = [
        job("Quant Analyst", url="https://uk.linkedin.com/jobs/view/quant-analyst-123456789?trk=x"),
        job("QUANT ANALYST", "Barclays Bank PLC", "London", url="https://www.efinancialcareers.com/j.id25009999",
            source="eFinancialCareers"),
        job("Risk Analyst", "HSBC", url="https://www.linkedin.com/jobs/view/4406717649?refId=abc"),
        job("Quant Analyst", "Barclays", "Glasgow, Scotland, United Kingdom", url="https://x/glasgow"),
        job("Quant Analyst", "Barclays", "Dublin, Ireland", url="https://x/new"),
    ]
    new, repeats = only_new(run2, seen)
    assert [j.location for j in new] == ["Dublin, Ireland"] and repeats == 4


def test_same_job_in_several_cities_of_one_country_is_one_job():
    a = job("Quant Analyst", url="https://www.linkedin.com/jobs/view/1111111111")
    # One posting per city, each with its own LinkedIn ID: still one job.
    assert same(a, job("Quant Analyst", location="Edinburgh, Scotland, United Kingdom",
                       url="https://www.linkedin.com/jobs/view/2222222222"))
    assert same(a, job("Quant Analyst", location="2 Locations", url="https://x/2"))
    # Spellings of one city, and a street address.
    assert same(job("Analyst", "Deutsche Bank", "Madrid Paseo Castellana 18", url="https://a/1"),
                job("Analyst", "Deutsche Bank", "Madrid, Community of Madrid, Spain", url="https://a/2"))
    assert same(job("Analyst", "Verisk", "München, Bavaria, Germany", url="https://a/1"),
                job("Analyst", "Verisk", "Munich, Germany", url="https://a/2"))
    assert dedup.location_key("Frankfurt am Main, HE, Germany") == dedup.location_key("Frankfurt, Germany")
    # Another country is another job (a different visa).
    assert not same(a, job("Quant Analyst", location="Dublin, Ireland", url="https://x/3"))
    out = collapse([a, job("Quant Analyst", location="Edinburgh, Scotland, United Kingdom", url="https://x/4"),
                    job("Quant Analyst", location="Stirling, Scotland, United Kingdom", url="https://x/5")])
    assert len(out) == 1
    assert out[0].where.endswith("(also Edinburgh, Stirling)")


def test_all_jobs_so_far_sheet(tmp_path):
    seen = SeenStore(tmp_path / "seen.json")
    seen.add(job("Risk Analyst", "HSBC", url="https://a/1"), "job", "2026-12-01T06:00:00")
    # An older duplicate kept from before the looser rules: shown once in the sheet.
    seen.listings.append(Listing.of(job("Risk Analyst", "HSBC", "Leeds, England, United Kingdom",
                                        url="https://a/2"), "job", "2026-12-02T06:00:00"))
    new = job("Quant Analyst", url="https://b/1")
    path = write_workbook([new], {new.key}, {}, tmp_path / "x.xlsx", history=seen.listings)
    ws = load_workbook(path)["All Jobs So Far"]
    rows = [[c.value for c in r] for r in ws.iter_rows(min_row=2)]
    assert [(r[0], r[2]) for r in rows] == [("NEW", "Quant Analyst"), ("Shown before", "Risk Analyst")]
    assert rows[1][4].endswith("(also Leeds)")


def test_no_new_items_message(tmp_path):
    path = write_workbook([], set(), {}, tmp_path / "empty.xlsx", [], set(), [], set(), repeats=5)
    wb = load_workbook(path)
    assert wb["Jobs"]["A2"].value == dedup.NO_NEW_MESSAGE
    assert wb["Run Summary"]["A1"].value == dedup.NO_NEW_MESSAGE
    msg = build_email([], set(), {}, path, "a@x", "b@x", hackathons=[], startups=[])
    assert msg.get_body(("plain",)).get_content().strip() == \
        "No new unique items found. All results were duplicates of previously identified listings."


def test_seed_from_excel(tmp_path):
    jobs = [job("Quant Analyst", url="https://www.linkedin.com/jobs/view/123456789")]
    path = write_workbook(jobs, {jobs[0].key}, {}, tmp_path / "quant_jobs_2026-11-13_1137.xlsx")
    seen = SeenStore(tmp_path / "seen.json")
    assert dedup.seed_from_excel(seen, path) == 1
    assert seen.find(job("Quant Analyst", url="https://www.linkedin.com/jobs/view/123456789?trk=1"))
    assert seen.listings[0].first_shown == "2026-11-13T11:37:00"
