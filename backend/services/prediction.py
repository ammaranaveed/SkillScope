"""Run both saved models for one user input and combine the answers."""

from __future__ import annotations

from backend.schemas import PredictRequest, PredictResponse, RankedLabel, TrackResult
from backend.settings import Settings
from skillscope.ml.labels import family_of
from skillscope.ml.predict import load_info, predict_job
from skillscope.ml.tracks import TRACKS

TRACK_TITLES = {
    "skills_only": "Skills-only model (7 role families)",
    "title_skills": "Title + skills model (10 job categories)",
}


class ModelUnavailable(RuntimeError):
    """A saved model file is missing on this server."""


def _run_track(settings: Settings, payload: PredictRequest, track: str):
    """Return (card, raw result, reason). Exactly one of card or reason is None."""
    try:
        raw = predict_job(
            track,
            payload.job_title,
            payload.skills,
            payload.schedule,
            payload.remote,
            top_k=3,
            models_dir=settings.models_dir,
        )
    except ValueError as error:  # not enough input for this model
        return None, None, str(error)
    except FileNotFoundError as error:
        raise ModelUnavailable(str(error)) from error

    info = load_info(track, settings.models_dir)
    card = TrackResult(
        track=track,
        title=TRACK_TITLES[track],
        description=TRACKS[track].description,
        predictions=[RankedLabel(**item) for item in raw["predictions"]],
        trained_at=info.get("trained_at_utc"),
        test_macro_f1=(info.get("test_metrics") or {}).get("macro_f1"),
    )
    return card, raw, None


def run_prediction(settings: Settings, payload: PredictRequest) -> PredictResponse:
    cards: dict[str, TrackResult | None] = {}
    raws: dict[str, dict] = {}
    unavailable: dict[str, str] = {}

    for track in ("skills_only", "title_skills"):
        card, raw, reason = _run_track(settings, payload, track)
        cards[track] = card
        if raw is not None:
            raws[track] = raw
        if reason is not None:
            unavailable[track] = reason

    if not raws:
        raise ValueError("Enter a job title, or at least one skill the model knows.")

    first = raws.get("skills_only") or raws["title_skills"]

    agreement = None
    if cards["skills_only"] and cards["title_skills"]:
        title_top = cards["title_skills"].predictions[0].label
        skills_top = cards["skills_only"].predictions[0].label
        agreement = family_of(title_top) == skills_top

    notes = ["Scores rank the options against each other. They are not probabilities."]
    if cards["skills_only"]:
        notes.append(
            "The skills-only model is a ranked suggestion: skills overlap a lot between roles "
            "(for example Business Analyst and Data Analyst)."
        )
    if cards["title_skills"]:
        notes.append(
            "The title model is strongest for job titles it has seen before; "
            "unusual titles are harder for it."
        )
    if agreement is False:
        notes.append("The two models point to different role families: compare both answers.")

    return PredictResponse(
        skills_only=cards["skills_only"],
        title_skills=cards["title_skills"],
        unavailable=unavailable,
        skills_used=first["skills_used"],
        unrecognised_skills=first["unrecognised_skills"],
        family_agreement=agreement,
        notes=notes,
    )