"""Smoke tests: is the project set up correctly?"""

from skillscope.config import DATA_RAW, PROJECT_ROOT


def test_project_root_is_correct():
    # If paths are wrong, everything later breaks, so check it first.
    assert (PROJECT_ROOT / "pyproject.toml").exists()


def test_core_libraries_import():
    import joblib
    import pandas
    import sklearn

    assert pandas.__version__
    assert sklearn.__version__
    assert joblib.__version__


def test_raw_data_folder_exists():
    assert DATA_RAW.exists()