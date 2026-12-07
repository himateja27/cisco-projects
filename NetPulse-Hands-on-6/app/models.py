from datetime import datetime
from ipaddress import IPv4Address, ip_address
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "device_id": "RTR-101",
                    "name": "Branch Router",
                    "device_type": "router",
                    "ip_address": "192.168.10.1",
                    "status": "online",
                }
            ]
        }
    )

    device_id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"

    @field_validator("device_id", "name")
    @classmethod
    def validate_nonblank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4_address(cls, value: str) -> str:
        try:
            address = ip_address(value)
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 address") from exc

        if not isinstance(address, IPv4Address):
            raise ValueError("ip_address must be a valid IPv4 address")
        return value


class DeviceResponse(DeviceCreate):
    pass


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool
