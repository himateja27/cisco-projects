from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.db.database import get_session
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
    ProbeResponse,
    StatusUpdate,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()


def get_device_service(session=Depends(get_session, scope="function")) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


ServiceDependency = Annotated[
    DeviceService, Depends(get_device_service, scope="function")
]


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=201,
    responses={409: {"description": "A device with this ID already exists"}},
)
def register_device(device: DeviceCreate, service: ServiceDependency) -> DeviceResponse:
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    service: ServiceDependency,
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = None,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int | None, Query(ge=0)] = None,
) -> list[DeviceResponse]:
    return service.list(
        status=status,
        device_type=device_type,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/devices/summary", response_model=DeviceSummaryResponse)
def get_device_summary(service: ServiceDependency) -> DeviceSummaryResponse:
    return DeviceSummaryResponse.model_validate(service.get_device_summary())


def require_device(device_id: str, service: ServiceDependency) -> DeviceResponse:
    return service.get(device_id)


@router.get("/devices/{device_id}/probe", response_model=ProbeResponse, responses={404: {"description": "Device not found"}})
async def probe_device(
    device_id: str,
    existing_device: Annotated[
        DeviceResponse, Depends(require_device, scope="function")
    ],
) -> ProbeResponse:
    result = await simulate_device_probe(existing_device.device_id)
    return ProbeResponse.model_validate(result)


@router.get("/devices/{device_id}", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def get_device(device_id: str, service: ServiceDependency) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(
    device_id: str, update: StatusUpdate, service: ServiceDependency
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(service: ServiceDependency) -> list[AlertResponse]:
    return service.list_alerts()
