"""The FastAPI application.

Run from the project root:  uvicorn backend.main:app --reload --port 8000
Interactive API docs:       http://127.0.0.1:8000/docs
"""

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, Response

from backend import __version__
from backend.routers import analytics, drift, health, jobs, models, predict, sync
from backend.services.prediction import ModelUnavailable
from backend.services.reports import ReportMissing
from backend.settings import Settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("skillscope.api")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Tests pass their own Settings (temporary folders)."""
    settings = settings or Settings()
    app = FastAPI(
        title="SkillScope API",
        version=__version__,
        description=(
            "Job-market analytics and role suggestions. Live listings come from Arbeitnow and "
            "Remotive and always link back to their source. Model scores are rankings, not "
            "probabilities."
        ),
    )
    app.state.settings = settings

    # Only the listed frontend origins may call the API from a browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
        allow_credentials=False,
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        logger.info(
            "%s %s -> %s (%.0f ms)",
            request.method, request.url.path, response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        return response

    @app.exception_handler(ReportMissing)
    async def report_missing(_request: Request, error: ReportMissing):
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(ModelUnavailable)
    async def model_unavailable(_request: Request, error: ModelUnavailable):
        logger.error("Model unavailable: %s", error)
        return JSONResponse(
            status_code=503, content={"detail": "A model file is not available on this server."}
        )

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, error: Exception):
        logger.exception("Unhandled error")
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        """The API has no home page: send visitors to the interactive documentation."""
        return RedirectResponse(url="/docs")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        """Browsers ask for this automatically; answer 'nothing here' without an error."""
        return Response(status_code=204)

    for module in (health, predict, jobs, analytics, models, sync, drift):
        app.include_router(module.router)
    return app


app = create_app()