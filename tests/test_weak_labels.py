"""Tests for the title-based weak labels."""

from skillscope.ml.weak_labels import weak_label


def test_clear_titles_get_the_right_family():
    expected = {
        "Senior Data Scientist (m/f/d)": "Data Scientist",
        "Data Engineer": "Data Engineer",
        "Analytics Engineer": "Data Engineer",
        "Data Analyst": "Data Analyst",
        "BI Developer": "Data Analyst",
        "Business Analyst - Finance": "Business Analyst",
        "Cloud Engineer": "Cloud Engineer",
        "Site Reliability Engineer": "Cloud Engineer",
        "Backend Engineer (Go)": "Software Engineer",
        "Software Developer": "Software Engineer",
        "AI Engineer": "Machine Learning Engineer",
        "MLOps Engineer": "Machine Learning Engineer",
    }
    for title, family in expected.items():
        assert weak_label(title) == family, title


def test_data_scientist_title_beats_machine_learning():
    # The 2023 dataset labels such titles Data Scientist.
    assert weak_label("Data Scientist-Machine Learning") == "Data Scientist"
    assert weak_label("Machine Learning Data Scientist") == "Data Scientist"


def test_german_titles():
    assert weak_label("Datenanalyst (m/w/d)") == "Data Analyst"
    assert weak_label("Dateningenieur (m/w/d)") == "Data Engineer"
    assert weak_label("Softwareentwickler (m/w/d)") == "Software Engineer"


def test_unrelated_titles_have_no_label():
    assert weak_label("Enterprise Account Executive (DACH)") is None
    assert weak_label("Strategy & Operations Intern - Ops Focus") is None
    assert weak_label("Regional Sales Director, Growth (Germany)") is None


def test_empty_title():
    assert weak_label("") is None
    assert weak_label(None) is None


def test_non_engineering_roles_are_excluded():
    assert weak_label("Senior Product Manager, Data Platform - PDEGO") is None
    assert weak_label("Technical Product Owner - Data Science") is None
    assert weak_label("Account Manager, Cloud Services") is None


def test_data_platform_needs_an_engineer():
    assert weak_label("Head of Data Platform (m/f/d)") is None
    assert weak_label("Data Platform Engineer") == "Data Engineer"


def test_bi_analysts_follow_the_dataset_convention():
    assert weak_label("Business Intelligence Analyst (Junior/Senior)") == "Business Analyst"
    assert weak_label("Reporting Analyst") == "Business Analyst"
    assert weak_label("IT Business Analyst (m/w/d) Business Intelligence") == "Business Analyst"
    assert weak_label("BI Developer") == "Data Analyst"


def test_data_science_engineer_is_a_data_engineer():
    assert weak_label("Senior Data Science Engineer - Machine Learning") == "Data Engineer"
    assert weak_label("Data Science Engineers") == "Data Engineer"


def test_devops_is_not_labelled():
    assert weak_label("Senior DevOps Engineer") is None
    assert weak_label("Ingénieur devops") is None