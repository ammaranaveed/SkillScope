"""Request and response models (Pydantic) for the SkillScope API."""

from pydantic import BaseModel, Field, field_validator

MAX_TITLE_CHARS = 200
MAX_SKILLS = 50
MAX_SKILL_CHARS = 60
MAX_SKILLS_TEXT_CHARS = 2000


class PredictRequest(BaseModel):
    """What a user may send to POST /api/predict."""

    job_title: str = Field(default="", max_length=MAX_TITLE_CHARS)
    skills: str | list[str] = Field(default="")
    schedule: str | None = Field(default=None, max_length=40)
    remote: bool = False

    @field_validator("skills")
    @classmethod
    def check_skills(cls, value: str | list[str]) -> str | list[str]:
        if isinstance(value, str):
            if len(value) > MAX_SKILLS_TEXT_CHARS:
                raise ValueError(f"skills text is longer than {MAX_SKILLS_TEXT_CHARS} characters")
            return value
        if len(value) > MAX_SKILLS:
            raise ValueError(f"at most {MAX_SKILLS} skills are allowed")
        if any(len(item) > MAX_SKILL_CHARS for item in value):
            raise ValueError(f"each skill must be at most {MAX_SKILL_CHARS} characters")
        return value


class RankedLabel(BaseModel):
    label: str
    score: float  # a margin used to rank the labels, NOT a probability


class TrackResult(BaseModel):
    track: str
    title: str
    description: str
    predictions: list[RankedLabel]
    trained_at: str | None = None
    test_macro_f1: float | None = None


class PredictResponse(BaseModel):
    skills_only: TrackResult | None = None
    title_skills: TrackResult | None = None
    unavailable: dict[str, str] = Field(default_factory=dict)
    skills_used: list[str]
    unrecognised_skills: list[str]
    family_agreement: bool | None = None
    notes: list[str]


class JobItem(BaseModel):
    id: int
    source: str
    source_name: str
    title: str
    company: str
    location: str
    remote: bool
    posted_at: str | None
    url: str
    skills: list[str]
    n_skills: int
    role_family: str | None


class JobsPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[JobItem]
    attribution: list[dict[str, str]]


class HealthResponse(BaseModel):
    status: str
    database: str
    jobs: int | None
    models: dict[str, bool]
    version: str