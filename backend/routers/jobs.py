"""GET /api/jobs and /api/jobs/filters"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from backend.deps import SettingsDep
from backend.schemas import JobsPage
from backend.services import jobs as jobs_service
from backend.services.common import FAMILIES

router = APIRouter(prefix="/api", tags=["jobs"])


@router.get("/jobs", response_model=JobsPage)
def search_jobs(
    settings: SettingsDep,
    q: Annotated[str | None, Query(max_length=100, description="Search in the job title")] = None,
    source: Annotated[str | None, Query(pattern=r"^[a-z]{1,30}$")] = None,
    remote: bool | None = None,
    skill: Annotated[str | None, Query(max_length=60)] = None,
    family: Annotated[str | None, Query(max_length=40)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> JobsPage:
    """Live job listings, newest first. Every item links back to its original source."""
    if family and family not in FAMILIES:
        raise HTTPException(
            status_code=422, detail=f"Unknown family. Choose from: {', '.join(FAMILIES)}"
        )
    return jobs_service.list_jobs(
        settings, q=q, source=source, remote=remote, skill=skill,
        family=family, limit=limit, offset=offset,
    )


@router.get("/jobs/filters")
def job_filters(settings: SettingsDep) -> dict:
    """Options for the filters on the Explore Jobs page."""
    return jobs_service.filter_options(settings)