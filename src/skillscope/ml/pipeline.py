"""The scikit-learn Pipeline: text features + classifier in one object."""

from __future__ import annotations

from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from skillscope.config import RANDOM_STATE
from skillscope.etl.clean import SKILL_SEPARATOR

# Which input columns each experiment may use.
FEATURE_SETS = ("skills", "title", "both")


def split_skills(text: str) -> list[str]:
    """Turn 'python|sql|power bi' into ['python', 'sql', 'power bi'].

    This is a normal module-level function (not a lambda) on purpose:
    joblib can only save a Pipeline if the functions inside it can be pickled.
    """
    return [skill for skill in text.split(SKILL_SEPARATOR) if skill]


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


def build_pipeline(
    feature_set: str = "skills",
    classifier: BaseEstimator | None = None,
) -> Pipeline:
    """Build an untrained Pipeline: ColumnTransformer -> classifier.

    feature_set: "skills", "title" or "both".
    The Pipeline expects a DataFrame with columns 'skills' and/or 'job_title'.
    """
    if feature_set not in FEATURE_SETS:
        raise ValueError(f"feature_set must be one of {FEATURE_SETS}, got {feature_set!r}")

    transformers = []
    if feature_set in ("skills", "both"):
        transformers.append(("skills", _skills_vectorizer(), "skills"))
    if feature_set in ("title", "both"):
        transformers.append(("title", _title_vectorizer(), "job_title"))

    if classifier is None:
        # class_weight="balanced": rare classes count more, which helps macro-F1.
        classifier = LinearSVC(
            class_weight="balanced", max_iter=2000, random_state=RANDOM_STATE
        )

    return Pipeline(
        steps=[
            ("features", ColumnTransformer(transformers, remainder="drop")),
            ("model", classifier),
        ]
    )