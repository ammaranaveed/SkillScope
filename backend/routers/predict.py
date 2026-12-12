"""POST /api/predict"""

from fastapi import APIRouter, HTTPException

from backend.deps import SettingsDep
from backend.schemas import PredictRequest, PredictResponse
from backend.services.prediction import run_prediction

router = APIRouter(prefix="/api", tags=["prediction"])


@router.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest, settings: SettingsDep) -> PredictResponse:
    """Rank role suggestions for a job title and/or a list of skills.

    The skills-only model never sees the title. Scores are margins, not probabilities.
    """
    try:
        return run_prediction(settings, payload)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error