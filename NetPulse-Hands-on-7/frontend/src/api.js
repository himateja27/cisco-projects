"use strict";
import { deviceStatuses, deviceTypes } from './types'

function isRecord(value) {
  return typeof value === "object" && value !== null;
}
function isDevice(value) {
  if (!isRecord(value)) return false;
  return typeof value.device_id === "string" && typeof value.name === "string" && deviceTypes.includes(value.device_type) && typeof value.ip_address === "string" && deviceStatuses.includes(value.status);
}
function isCount(value) {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}
function isDeviceAnalytics(value) {
  if (!isRecord(value)) return false;
  const isDeviceType = (type) => deviceTypes.includes(type);
  const isStatus = (status) => deviceStatuses.includes(status);
  return isCount(value.total_devices) && isCount(value.online_devices) && isCount(value.offline_devices) && isCount(value.total_alerts) && Array.isArray(value.device_counts_by_type_and_status) && value.device_counts_by_type_and_status.every(
    (row) => isRecord(row) && isDeviceType(row.device_type) && isStatus(row.status) && isCount(row.count)
  ) && Array.isArray(value.alert_counts_per_device) && value.alert_counts_per_device.every(
    (row) => isRecord(row) && typeof row.device_id === "string" && typeof row.name === "string" && isDeviceType(row.device_type) && isCount(row.alert_count)
  ) && Array.isArray(value.repeated_alert_devices) && value.repeated_alert_devices.every(
    (row) => isRecord(row) && typeof row.device_id === "string" && typeof row.name === "string" && isDeviceType(row.device_type) && isCount(row.alert_count)
  ) && Array.isArray(value.latest_alerts) && value.latest_alerts.every(
    (row) => isRecord(row) && isCount(row.alert_id) && typeof row.device_id === "string" && (typeof row.device_name === "string" || row.device_name === null) && typeof row.message === "string" && typeof row.timestamp === "string"
  );
}
function validationMessage(detail) {
  if (typeof detail === "string") return detail;
  if (!Array.isArray(detail)) return null;
  const messages = detail.flatMap((item) => {
    if (!isRecord(item) || typeof item.msg !== "string") return [];
    const location = Array.isArray(item.loc) ? item.loc.filter((part) => typeof part === "string" && part !== "body").join(" ") : "";
    return [location ? `${location}: ${item.msg}` : item.msg];
  });
  return messages.length > 0 ? messages.join("; ") : null;
}
async function request(url, init) {
  let response;
  try {
    response = await fetch(url, init);
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === "AbortError") throw cause;
    throw new Error("Could not reach the NetPulse API. Check that FastAPI is running.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = isRecord(payload) ? validationMessage(payload.detail) : null;
    throw new Error(detail ?? `Device request failed with status ${response.status}`);
  }
  return response;
}
export async function fetchDevices(signal, filters = {}) {
  const params = new URLSearchParams();
  if (filters.search?.trim()) params.set("search", filters.search.trim());
  if (filters.status) params.set("status", filters.status);
  if (filters.device_type) params.set("device_type", filters.device_type);
  const query = params.toString();
  const response = await request(`/api/devices${query ? `?${query}` : ""}`, {
    headers: { Accept: "application/json" },
    signal
  });
  const payload = await response.json();
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error("The device response did not match the expected format");
  }
  return payload;
}
export async function createDevice(device) {
  const response = await request("/api/devices", {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json"
    },
    body: JSON.stringify(device)
  });
  const payload = await response.json();
  if (!isDevice(payload)) {
    throw new Error("The device response did not match the expected format");
  }
  return payload;
}
export async function fetchDeviceAnalytics(signal) {
  const response = await request("/api/analytics/devices", {
    headers: { Accept: "application/json" },
    signal
  });
  const payload = await response.json();
  if (!isDeviceAnalytics(payload)) {
    throw new Error("The analytics response did not match the expected format");
  }
  return payload;
}
