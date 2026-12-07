from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.models import (
	AlertResponse,
	DeviceCreate,
	DeviceResponse,
	DeviceStatus,
	StatusUpdate,
)
from app.services.device_service import DeviceService

router = APIRouter()


def get_device_service(request: Request) -> DeviceService:
	return request.app.state.device_service


ServiceDependency = Annotated[DeviceService, Depends(get_device_service)]


@router.post(
	"/devices",
	response_model=DeviceResponse,
	status_code=201,
	responses={409: {"description": "A device with this ID already exists"}},
	summary="Register a device",
)
def register_device(
	device: DeviceCreate, service: ServiceDependency
) -> DeviceResponse:
	return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse], summary="List devices")
def list_devices(service: ServiceDependency) -> list[DeviceResponse]:
	return service.list()


@router.get(
	"/devices/{device_id}",
	response_model=DeviceResponse,
	responses={404: {"description": "Device not found"}},
	summary="Get a device",
)
def get_device(device_id: str, service: ServiceDependency) -> DeviceResponse:
	return service.get(device_id)


@router.patch(
	"/devices/{device_id}/status",
	response_model=DeviceResponse,
	responses={404: {"description": "Device not found"}},
	summary="Update device status",
)
def update_device_status(
	device_id: str,
	update: StatusUpdate,
	service: ServiceDependency,
) -> DeviceResponse:
	return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse], summary="List alerts")
def list_alerts(service: ServiceDependency) -> list[AlertResponse]:
	return service.list_alerts()


@router.get("/health", response_model=dict[str, str], summary="Health check")
def health() -> dict[str, str]:
	return {"status": "ok"}
