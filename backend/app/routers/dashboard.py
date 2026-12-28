"""The dashboard endpoint: check the input and call the service."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.routers.dependencies import CurrentUser, DbSession
from app.schemas.dashboard import DashboardResponse, WeekRange
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard(
    week: Annotated[WeekRange, Query()], user: CurrentUser, db: DbSession
) -> DashboardResponse:
    return dashboard_service.get_dashboard(db, user, week)
