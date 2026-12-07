from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db.models import AlertRow, DeviceRow
from app.logging_config import configure_logging, safe_device_id
from app.middleware.request_id import RequestContextMiddleware
from app.routes.analytics import router as analytics_router
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

logger = structlog.get_logger("netpulse.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    Base.metadata.create_all(bind=engine)
    for index in AlertRow.__table__.indexes:
        index.create(bind=engine, checkfirst=True)
    yield


app = FastAPI(title="NetPulse", version="4.0", lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)
app.include_router(router)
app.include_router(analytics_router)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
    request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
    logger.warning(
        "duplicate_device_registration",
        error_type=type(exc).__name__,
        device_id=safe_device_id(exc.device_id),
    )
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
    request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
    logger.warning(
        "unknown_device_request",
        error_type=type(exc).__name__,
        device_id=safe_device_id(exc.device_id),
    )
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
