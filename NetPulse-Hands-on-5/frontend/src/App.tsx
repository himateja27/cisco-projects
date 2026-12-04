import { useEffect, useState, type ComponentType } from 'react'
import {
  Activity,
  Network,
  Server,
  Wifi,
  WifiOff,
  type LucideProps,
} from 'lucide-react'

import { fetchDevices } from './api'
import type { Device } from './types'

interface MetricCardProps {
  label: string
  value: number | null
  detail: string
  icon: ComponentType<LucideProps>
  tone: 'total' | 'online' | 'offline'
}

function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone,
}: MetricCardProps) {
  return (
    <article className={`metric metric--${tone}`}>
      <div className="metric__heading">
        <span className="metric__icon" aria-hidden="true">
          <Icon size={20} strokeWidth={1.8} />
        </span>
        <h2>{label}</h2>
      </div>
      <strong className="metric__value">{value ?? '--'}</strong>
      <p>{detail}</p>
    </article>
  )
}

function DeviceTable({ devices }: { devices: Device[] }) {
  if (devices.length === 0) {
    return (
      <div className="empty-state" role="status">
        <Network size={28} strokeWidth={1.6} aria-hidden="true" />
        <h3>No devices available</h3>
        <p>The device inventory is currently empty.</p>
      </div>
    )
  }

  return (
    <div className="table-wrap">
      <table>
        <caption className="sr-only">Network device inventory</caption>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Name</th>
            <th scope="col">Type</th>
            <th scope="col">IP address</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => (
            <tr key={device.device_id}>
              <td className="device-id">{device.device_id}</td>
              <th scope="row">{device.name}</th>
              <td className="device-type">{device.device_type}</td>
              <td className="ip-address">{device.ip_address}</td>
              <td>
                <span className={`status status--${device.status}`}>
                  <span className="status__dot" aria-hidden="true" />
                  {device.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function App() {
  const [devices, setDevices] = useState<Device[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    fetchDevices(controller.signal)
      .then((records) => {
        setDevices(records)
        setError(null)
      })
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === 'AbortError') return
        setError(cause instanceof Error ? cause.message : 'Unable to load devices')
      })

    return () => controller.abort()
  }, [])

  const isLoading = devices === null && error === null
  const totalDevices = devices?.length ?? null
  const onlineDevices = devices?.filter(({ status }) => status === 'online').length ?? null
  const offlineDevices = devices?.filter(({ status }) => status === 'offline').length ?? null

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NetPulse dashboard home">
          <span className="brand__mark" aria-hidden="true">
            <Activity size={22} strokeWidth={2} />
          </span>
          <span>NetPulse</span>
        </a>
        <span className="topbar__context">Network operations</span>
      </header>

      <main>
        <section className="page-heading" aria-labelledby="dashboard-title">
          <div>
            <p className="eyebrow">Infrastructure overview</p>
            <h1 id="dashboard-title">Device dashboard</h1>
          </div>
          <div className="heading-icon" aria-hidden="true">
            <Server size={34} strokeWidth={1.4} />
          </div>
        </section>

        <section className="metrics" aria-label="Device summary">
          <MetricCard
            label="Total Devices"
            value={totalDevices}
            detail="Registered inventory"
            icon={Network}
            tone="total"
          />
          <MetricCard
            label="Online Devices"
            value={onlineDevices}
            detail="Current online status"
            icon={Wifi}
            tone="online"
          />
          <MetricCard
            label="Offline Devices"
            value={offlineDevices}
            detail="Current offline status"
            icon={WifiOff}
            tone="offline"
          />
        </section>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory__heading">
            <div>
              <p className="eyebrow">Live inventory</p>
              <h2 id="inventory-title">Network devices</h2>
            </div>
            {devices !== null && (
              <span className="record-count">
                {devices.length} {devices.length === 1 ? 'record' : 'records'}
              </span>
            )}
          </div>

          {isLoading && (
            <div className="loading-state" role="status" aria-live="polite">
              <span className="loading-state__pulse" aria-hidden="true" />
              <p>Loading devices...</p>
            </div>
          )}

          {error && (
            <div className="error-state" role="alert">
              <WifiOff size={24} strokeWidth={1.8} aria-hidden="true" />
              <div>
                <h3>Unable to load devices</h3>
                <p>{error}</p>
              </div>
            </div>
          )}

          {devices !== null && <DeviceTable devices={devices} />}
        </section>
      </main>
    </div>
  )
}
