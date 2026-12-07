from app.models import DeviceAnalyticsResponse
from app.repositories.sqlalchemy_analytics_repository import (
    SQLAlchemyAnalyticsRepository,
)


class DeviceAnalyticsService:
    def __init__(self, repository: SQLAlchemyAnalyticsRepository) -> None:
        self.repository = repository

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        return DeviceAnalyticsResponse.model_validate(
            self.repository.get_device_analytics()
        )