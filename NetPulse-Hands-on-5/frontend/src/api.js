import { deviceStatuses, deviceTypes } from './types'

function isRecord(value) {
  return typeof value === 'object' && value !== null
}

function isDevice(value) {
  return (
    isRecord(value) &&
    typeof value.device_id === 'string' &&
    typeof value.name === 'string' &&
    deviceTypes.includes(value.device_type) &&
    typeof value.ip_address === 'string' &&
    deviceStatuses.includes(value.status)
  )
}

export async function fetchDevices(signal) {
  const response = await fetch('/api/devices', {
    headers: { Accept: 'application/json' },
    signal,
  })

  if (!response.ok) {
    throw new Error(`Device request failed with status ${response.status}`)
  }

  const payload = await response.json()
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error('The device response did not match the expected format')
  }

  return payload
}