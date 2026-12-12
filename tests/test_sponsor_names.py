"""Employers named one way in job ads and another on the government sponsor lists."""
from jobscraper import sponsor_registers as sr


def _registers():
    return sr.SponsorRegisters(
        data={
            "UK": ["pricewaterhousecoopers", "brevanhowardassetmanagement", "deutscheborse", "marsh",
                   "nationwidechildrenshospital", "kpmg", "creditagricolecorporateinvestmentlondon"],
            "US": ["bofasecurities", "merrilllynch", "citibank"],
            "NL": ["01031782", "01035286", "01035327"],
        },
        details={}, uk_cos={},
    )


def test_brand_names_match_legal_names():
    reg = _registers()
    assert reg.status("PwC", "London, UK") == "Yes (UK register)"
    assert reg.status("PwC Singapore", "Singapore") == "Sponsors in UK"   # office name taken off
    assert reg.status("KPMG South Africa", "Johannesburg") == "Sponsors in UK"
    assert reg.status("Brevan Howard", "London, England, United Kingdom") == "Yes (UK register)"
    assert reg.status("Bank of America", "New York, NY") == "Yes (US register)"
    assert reg.status("Deutsche Börse Group", "Frankfurt, Germany") == "Sponsors in UK"   # accents
    assert reg.status("Marsh Agency", "London, UK") == "Yes (UK register)"   # target institution
    assert reg.status("Crédit Agricole CIB", "London, UK") == "Yes (UK register)"


def test_long_prefixes_only_for_legal_tails():
    reg = _registers()
    # "Nationwide" is not "Nationwide Children's Hospital".
    assert reg.status("Nationwide", "London, UK") == ""
    # A recruiter whose name starts like a target firm is not that firm.
    assert reg.status("Paragon Alpha - Hedge Fund Talent Business", "London, UK") == ""


def test_bank_of_america_keeps_its_name_when_cleaned():
    assert sr.clean("Bank of America") == "bankofamerica"
    assert sr.clean("BANK OF AMERICA, N.A.") == "bankofamerica"
    assert sr.clean("JPMORGAN CHASE BANK, N.A.") == "jpmorganchase"


def test_list_of_registration_numbers_counts_as_not_loaded():
    reg = _registers()
    assert reg.loaded == {"UK": True, "US": True, "NL": False}
