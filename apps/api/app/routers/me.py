"""GET /v2/me: the signed-in person, their roles and the areas of the rail they open."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.auth import CallerDependency, SessionDependency
from app.models.api.me import Me
from app.services import me_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Groups and roles"])


@router.get("/me", response_model=Me)
async def get_me(session: SessionDependency, caller: CallerDependency) -> Me:
    return await me_service.me(session, caller)
