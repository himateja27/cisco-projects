from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import router
from app.services.device_service import (
	DeviceAlreadyExistsError,
	DeviceNotFoundError,
	DeviceService,
)

app = FastAPI(
	title="NetPulse Device Monitoring API",
	version="1.0.0",
	description=(
		"A modular, in-memory device-monitoring API. FastAPI builds "
		"`/openapi.json` from these routes and Pydantic models."
	),
)

repository = InMemoryDeviceRepository()
app.state.device_service = DeviceService(repository)
app.include_router(router)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
	request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
	return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
	request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
	return JSONResponse(status_code=404, content={"detail": str(exc)})
