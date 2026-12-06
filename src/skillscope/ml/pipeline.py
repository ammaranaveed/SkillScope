"""The scikit-learn Pipeline: preprocessing + classifier in one object."""

from __future__ import annotations

import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC

from skillscope.config import RANDOM_STATE
from skillscope.etl.clean import SKILL_SEPARATOR

# Text-only feature sets (used by the baseline experiments).
FEATURE_SETS = ("skills", "title", "both")
# Feature sets that also use numeric + categorical metadata columns.
META_FEATURE_SETS = ("skills_meta", "full")
ALL_FEATURE_SETS = FEATURE_SETS + META_FEATURE_SETS

NUMERIC_COLUMNS = ["n_skills", "remote"]
CATEGORICAL_COLUMNS = ["schedule"]

CLASSIFIERS = {"LinearSVC": LinearSVC, "LogisticRegression": LogisticRegression}


def split_skills(text: str) -> list[str]:
    """Turn 'python|sql|power bi' into ['python', 'sql', 'power bi'].

    A normal module-level function (not a lambda) on purpose: joblib can only
    save a Pipeline if the functions inside it can be pickled.
    """
    return [skill for skill in text.split(SKILL_SEPARATOR) if skill]


def add_model_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Create the numeric/categorical columns the metadata features need.

    This only does row-by-row conversions (nothing is learned from the data),
    so it cannot leak information. It lives INSIDE the Pipeline, which means
    the API only has to provide: job_title, skills, job_schedule_type,
    job_work_from_home.
    """
    out = df.copy()
    skills = out["skills"].fillna("")
    out["n_skills"] = skills.map(lambda text: len(split_skills(text)))
    out["remote"] = out["job_work_from_home"].fillna(False).astype(int)
    out["schedule"] = out["job_schedule_type"].fillna("unknown").astype(str)
    return out


def make_classifier(name: str, params: dict | None = None) -> BaseEstimator:
    """Create a classifier by name with optional hyperparameters."""
    if name not in CLASSIFIERS:
        raise ValueError(f"Unknown classifier {name!r}. Choose from {sorted(CLASSIFIERS)}")
    defaults = {
        "random_state": RANDOM_STATE,
        "max_iter": 3000 if name == "LinearSVC" else 500,
    }
    return CLASSIFIERS[name](**{**defaults, **(params or {})})


def _skills_vectorizer() -> TfidfVectorizer:
    # Each skill is ONE token ("power bi" stays together).
    # binary=True: a skill is either listed or not, repeats do not matter.
    return TfidfVectorizer(
        tokenizer=split_skills,
        token_pattern=None,  # we supply our own tokenizer
        lowercase=False,     # skills are already lowercase
        binary=True,
    )


def _title_vectorizer() -> TfidfVectorizer:
    # Words and word pairs from the job title ("data engineer", "senior data").
    return TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=5,            # ignore very rare words
        max_features=50_000,
        sublinear_tf=True,
    )


def _numeric_transformer() -> Pipeline:
    # Median fills any missing number; StandardScaler puts columns on one scale.
    return Pipeline(
        [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )


def _categorical_transformer() -> OneHotEncoder:
    # One 0/1 column per category. Unseen categories are ignored, and very rare
    # ones (under 0.1% of rows) are grouped together.
    return OneHotEncoder(handle_unknown="ignore", min_frequency=0.001)


def build_pipeline(
    feature_set: str = "skills",
    classifier: BaseEstimator | None = None,
) -> Pipeline:
    """Build an untrained Pipeline: [prepare] -> ColumnTransformer -> classifier.

    feature_set:
      "skills", "title", "both"  -> text features only
      "skills_meta"              -> skills + numeric + categorical (NO title)
      "full"                     -> title + skills + numeric + categorical
    """
    if feature_set not in ALL_FEATURE_SETS:
        raise ValueError(
            f"feature_set must be one of {ALL_FEATURE_SETS}, got {feature_set!r}"
        )

    transformers = []
    if feature_set in ("skills", "both", "skills_meta", "full"):
        transformers.append(("skills", _skills_vectorizer(), "skills"))
    if feature_set in ("title", "both", "full"):
        transformers.append(("title", _title_vectorizer(), "job_title"))

    uses_meta = feature_set in META_FEATURE_SETS
    if uses_meta:
        transformers.append(("numeric", _numeric_transformer(), NUMERIC_COLUMNS))
        transformers.append(
            ("categorical", _categorical_transformer(), CATEGORICAL_COLUMNS)
        )

    if classifier is None:
        # class_weight="balanced": rare classes count more, which helps macro-F1.
        classifier = make_classifier("LinearSVC", {"class_weight": "balanced"})

    steps = []
    if uses_meta:
        steps.append(("prepare", FunctionTransformer(add_model_columns)))
    steps.append(("features", ColumnTransformer(transformers, remainder="drop")))
    steps.append(("model", classifier))
    return Pipeline(steps)