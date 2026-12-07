from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.sqlalchemy_analytics_repository import (
    SQLAlchemyAnalyticsRepository,
)
from app.services.analytics_service import DeviceAnalyticsService

router = APIRouter()


def get_analytics_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceAnalyticsService:
    return DeviceAnalyticsService(SQLAlchemyAnalyticsRepository(session))


AnalyticsServiceDependency = Annotated[
    DeviceAnalyticsService, Depends(get_analytics_service, scope="function")
]


@router.get("/analytics/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    service: AnalyticsServiceDependency,
) -> DeviceAnalyticsResponse:
    return service.get_device_analytics()