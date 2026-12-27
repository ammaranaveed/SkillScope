"""GET /api/analytics/overview, /skills and /trends.

Defines read-only analytics endpoints and delegates
data processing to the analytics service layer.
"""

from fastapi import APIRouter

from backend.deps import SettingsDep
from backend.services import analytics as analytics_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def overview(settings: SettingsDep) -> dict:
    """Live snapshot plus the 2023 summary."""
    return analytics_service.overview(settings)


@router.get("/skills")
def skills(settings: SettingsDep) -> dict:
    """Most listed skills, skill pairs and skills by role (2023), plus live top skills."""
    return analytics_service.skills_overview(settings)


@router.get("/trends")
def trends(settings: SettingsDep) -> dict:
    """Month-by-month 2023 postings and skill shares."""
    return analytics_service.trends(settings)
