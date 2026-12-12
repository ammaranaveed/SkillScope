"""Shared FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends, Request

from backend.settings import Settings


def get_settings(request: Request) -> Settings:
    """The settings object stored on the app when it was created."""
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_settings)]