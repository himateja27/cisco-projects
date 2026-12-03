from fastapi import APIRouter

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummaryResponse,
    ProbeResponse,
    StatusUpdate,
)
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=201,
    responses={409: {"description": "A device with this ID already exists"}},
)
def register_device(device: DeviceCreate) -> DeviceResponse:
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices() -> list[DeviceResponse]:
    return service.list()


@router.get("/devices/summary", response_model=DeviceSummaryResponse)
def get_device_summary() -> DeviceSummaryResponse:
    return DeviceSummaryResponse.model_validate(service.get_device_summary())


@router.get("/devices/{device_id}/probe", response_model=ProbeResponse, responses={404: {"description": "Device not found"}})
async def probe_device(device_id: str) -> ProbeResponse:
    service.get(device_id)
    result = await simulate_device_probe(device_id)
    return ProbeResponse.model_validate(result)


@router.get("/devices/{device_id}", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def get_device(device_id: str) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(device_id: str, update: StatusUpdate) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts() -> list[AlertResponse]:
    return service.list_alerts()
