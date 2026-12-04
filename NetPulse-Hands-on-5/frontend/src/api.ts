import type { Device } from './types'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isDevice(value: unknown): value is Device {
  if (!isRecord(value)) return false

  return (
    typeof value.device_id === 'string' &&
    typeof value.name === 'string' &&
    (value.device_type === 'router' ||
      value.device_type === 'switch' ||
      value.device_type === 'server') &&
    typeof value.ip_address === 'string' &&
    (value.status === 'online' || value.status === 'offline')
  )
}

export async function fetchDevices(signal: AbortSignal): Promise<Device[]> {
  const response = await fetch('/api/devices', {
    headers: { Accept: 'application/json' },
    signal,
  })

  if (!response.ok) {
    throw new Error(`Device request failed with status ${response.status}`)
  }

  const payload: unknown = await response.json()
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error('The device response did not match the expected format')
  }

  return payload
}
