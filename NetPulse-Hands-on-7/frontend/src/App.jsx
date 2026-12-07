"use strict";
import { useEffect, useState } from "react";
import {
  Activity,
  Network,
  Plus,
  Search,
  Server,
  Wifi,
  WifiOff,
  X
} from "lucide-react";
import { createDevice, fetchDeviceAnalytics, fetchDevices } from "./api";
function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone
}) {
  return <article className={`metric metric--${tone}`}>
      <div className="metric__heading">
        <span className="metric__icon" aria-hidden="true">
          <Icon size={20} strokeWidth={1.8} />
        </span>
        <h2>{label}</h2>
      </div>
      <strong className="metric__value">{value ?? "--"}</strong>
      <p>{detail}</p>
    </article>;
}
function DeviceTable({ devices, isFiltered }) {
  if (devices.length === 0) {
    return <div className="empty-state" role="status">
        <Network size={28} strokeWidth={1.6} aria-hidden="true" />
        <h3>{isFiltered ? "No matching devices" : "No devices available"}</h3>
        <p>
          {isFiltered ? "Try adjusting the search or filters." : "The device inventory is currently empty."}
        </p>
      </div>;
  }
  return <div className="table-wrap">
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
          {devices.map((device) => <tr key={device.device_id}>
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
            </tr>)}
        </tbody>
      </table>
    </div>;
}
function isValidIPv4(value) {
  const octets = value.split(".");
  return octets.length === 4 && octets.every((octet) => /^(0|[1-9]\d{0,2})$/.test(octet) && Number(octet) <= 255);
}
const deviceTypes = ["router", "switch", "server"];
function formatAlertTimestamp(value) {
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : date.toLocaleString();
}
function AnalyticsSection({
  analytics,
  isLoading,
  error
}) {
  return <section className="analytics-section" aria-labelledby="analytics-title">
      <div className="analytics-heading">
        <div>
          <p className="eyebrow">Inventory signals</p>
          <h2 id="analytics-title">Device analytics</h2>
        </div>
        {analytics && <span className="analytics-refresh">Live from SQLite</span>}
      </div>

      {isLoading && <div className="analytics-message" role="status" aria-live="polite">
          <span className="loading-state__pulse" aria-hidden="true" />
          <p>Loading analytics...</p>
        </div>}

      {error && <div className="error-state analytics-error" role="alert">
          <WifiOff size={22} strokeWidth={1.8} aria-hidden="true" />
          <div>
            <h3>Unable to load analytics</h3>
            <p>{error}</p>
          </div>
        </div>}

      {!isLoading && !error && analytics && <>
          <div className="analytics-grid">
            <section className="analytics-block" aria-labelledby="distribution-title">
              <div className="analytics-block__heading">
                <h3 id="distribution-title">Devices by type and status</h3>
                <div className="analytics-legend" aria-label="Status legend">
                  <span><i className="legend-dot legend-dot--online" />Online</span>
                  <span><i className="legend-dot legend-dot--offline" />Offline</span>
                </div>
              </div>
              {analytics.total_devices === 0 ? <p className="analytics-empty">No devices registered yet.</p> : <div className="device-distribution">
                  {deviceTypes.map((type) => {
    const online = analytics.device_counts_by_type_and_status.find(
      (row) => row.device_type === type && row.status === "online"
    )?.count ?? 0;
    const offline = analytics.device_counts_by_type_and_status.find(
      (row) => row.device_type === type && row.status === "offline"
    )?.count ?? 0;
    const maxCount = Math.max(
      1,
      ...deviceTypes.map(
        (deviceType) => analytics.device_counts_by_type_and_status.filter((row) => row.device_type === deviceType).reduce((total, row) => total + row.count, 0)
      )
    );
    return <div className="distribution-row" key={type}>
                        <span className="distribution-row__type">{type}</span>
                        <div
      className="stacked-bar"
      role="img"
      aria-label={`${type}: ${online} online, ${offline} offline`}
    >
                          <span
      className="stacked-bar__online"
      style={{ width: `${online / maxCount * 100}%` }}
    />
                          <span
      className="stacked-bar__offline"
      style={{ width: `${offline / maxCount * 100}%` }}
    />
                        </div>
                        <span className="distribution-row__total">{online + offline}</span>
                      </div>;
  })}
                </div>}
            </section>

            <section className="analytics-block" aria-labelledby="alerts-title">
              <div className="analytics-block__heading">
                <h3 id="alerts-title">Alert activity</h3>
              </div>
              <div className="alert-summary">
                <div>
                  <span>Total alerts</span>
                  <strong>{analytics.total_alerts}</strong>
                </div>
                <div>
                  <span>Devices with repeated alerts</span>
                  <strong>{analytics.repeated_alert_devices.length}</strong>
                </div>
              </div>
              <div className="repeated-alerts">
                <h4>Repeated-alert devices</h4>
                {analytics.repeated_alert_devices.length === 0 ? <p className="analytics-empty">No devices have repeated alerts.</p> : <div className="table-wrap">
                    <table>
                      <caption className="sr-only">Devices with multiple alerts</caption>
                      <thead>
                        <tr>
                          <th scope="col">Device</th>
                          <th scope="col">Type</th>
                          <th scope="col">Alerts</th>
                        </tr>
                      </thead>
                      <tbody>
                        {analytics.repeated_alert_devices.map((device) => <tr key={device.device_id}>
                            <th scope="row">
                              <span className="device-id">{device.device_id}</span>
                              <span className="repeated-alert-name">{device.name}</span>
                            </th>
                            <td className="device-type">{device.device_type}</td>
                            <td><strong>{device.alert_count}</strong></td>
                          </tr>)}
                      </tbody>
                    </table>
                  </div>}
              </div>
            </section>
          </div>

          <section className="latest-alerts" aria-labelledby="latest-alerts-title">
            <div className="analytics-block__heading">
              <h3 id="latest-alerts-title">Latest alerts</h3>
            </div>
            {analytics.latest_alerts.length === 0 ? <p className="analytics-empty">No alerts recorded.</p> : <div className="latest-alert-list">
                {analytics.latest_alerts.map((alert) => <article className="latest-alert" key={alert.alert_id}>
                    <div className="latest-alert__topline">
                      <strong>{alert.device_name ?? alert.device_id}</strong>
                      <time dateTime={alert.timestamp}>{formatAlertTimestamp(alert.timestamp)}</time>
                    </div>
                    <p>{alert.message}</p>
                    <span className="latest-alert__device-id">{alert.device_id}</span>
                  </article>)}
              </div>}
          </section>
        </>}
    </section>;
}
export default function App() {
  const [inventory, setInventory] = useState(null);
  const [devices, setDevices] = useState(null);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [deviceType, setDeviceType] = useState("all");
  const [refreshKey, setRefreshKey] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [analyticsError, setAnalyticsError] = useState(null);
  const [isAnalyticsLoading, setIsAnalyticsLoading] = useState(true);
  const [form, setForm] = useState({
    device_id: "",
    name: "",
    device_type: "router",
    ip_address: "",
    status: "online"
  });
  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    setError(null);
    Promise.all([
      fetchDevices(controller.signal),
      fetchDevices(controller.signal, {
        search,
        status: status === "all" ? void 0 : status,
        device_type: deviceType === "all" ? void 0 : deviceType
      })
    ]).then(([allDevices, matchingDevices]) => {
      setInventory(allDevices);
      setDevices(matchingDevices);
      setError(null);
    }).catch((cause) => {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setError(cause instanceof Error ? cause.message : "Unable to load devices");
    }).finally(() => {
      if (!controller.signal.aborted) setIsLoading(false);
    });
    return () => controller.abort();
  }, [search, status, deviceType, refreshKey]);
  useEffect(() => {
    const controller = new AbortController();
    setIsAnalyticsLoading(true);
    setAnalyticsError(null);
    fetchDeviceAnalytics(controller.signal).then(setAnalytics).catch((cause) => {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setAnalyticsError(
        cause instanceof Error ? cause.message : "Unable to load device analytics"
      );
    }).finally(() => {
      if (!controller.signal.aborted) setIsAnalyticsLoading(false);
    });
    return () => controller.abort();
  }, [refreshKey]);
  const totalDevices = inventory?.length ?? null;
  const onlineDevices = inventory?.filter(({ status: deviceStatus }) => deviceStatus === "online").length ?? null;
  const offlineDevices = inventory?.filter(({ status: deviceStatus }) => deviceStatus === "offline").length ?? null;
  const hasFilters = search.trim() !== "" || status !== "all" || deviceType !== "all";
  function clearFilters() {
    setSearch("");
    setStatus("all");
    setDeviceType("all");
  }
  async function handleSubmit(event) {
    event.preventDefault();
    setFormError(null);
    setSuccessMessage(null);
    const newDevice = {
      ...form,
      device_id: form.device_id.trim(),
      name: form.name.trim(),
      ip_address: form.ip_address.trim()
    };
    if (!newDevice.device_id || !newDevice.name) {
      setFormError("Device ID and name are required.");
      return;
    }
    if (!isValidIPv4(newDevice.ip_address)) {
      setFormError("Enter a valid IPv4 address, such as 192.168.1.10.");
      return;
    }
    setIsSubmitting(true);
    try {
      await createDevice(newDevice);
      setForm({
        device_id: "",
        name: "",
        device_type: "router",
        ip_address: "",
        status: "online"
      });
      setIsFormOpen(false);
      setSuccessMessage(`${newDevice.name} was added to the inventory.`);
      setRefreshKey((key) => key + 1);
    } catch (cause) {
      setFormError(cause instanceof Error ? cause.message : "Unable to register this device.");
    } finally {
      setIsSubmitting(false);
    }
  }
  return <div className="app-shell">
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

        <AnalyticsSection
    analytics={analytics}
    isLoading={isAnalyticsLoading}
    error={analyticsError}
  />

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory__heading">
            <div>
              <p className="eyebrow">Live inventory</p>
              <h2 id="inventory-title">Network devices</h2>
            </div>
            <div className="inventory__actions">
              {devices !== null && <span className="record-count">
                  {devices.length} {devices.length === 1 ? "record" : "records"}
                </span>}
              <button
    className="button button--primary"
    type="button"
    aria-expanded={isFormOpen}
    aria-controls="device-registration-form"
    onClick={() => {
      setIsFormOpen((open) => !open);
      setFormError(null);
    }}
  >
                {isFormOpen ? <X size={17} aria-hidden="true" /> : <Plus size={17} aria-hidden="true" />}
                {isFormOpen ? "Close form" : "Add Device"}
              </button>
            </div>
          </div>

          <div className="inventory-tools">
            <label className="filter-field search-field">
              <span>Search devices</span>
              <span className="search-control">
                <Search size={17} aria-hidden="true" />
                <input
    type="search"
    value={search}
    placeholder="ID, name, or IP address"
    onChange={(event) => setSearch(event.target.value)}
  />
              </span>
            </label>
            <label className="filter-field">
              <span>Status</span>
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="all">All</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-field">
              <span>Device Type</span>
              <select value={deviceType} onChange={(event) => setDeviceType(event.target.value)}>
                <option value="all">All</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button
    className="button button--quiet"
    type="button"
    onClick={clearFilters}
    disabled={!hasFilters}
  >
              Clear Filters
            </button>
          </div>

          {successMessage && <p className="form-message form-message--success" role="status">
              {successMessage}
            </p>}

          {isFormOpen && <section className="device-form-panel" aria-labelledby="add-device-title">
              <div className="device-form-panel__heading">
                <div>
                  <p className="eyebrow">Device registration</p>
                  <h3 id="add-device-title">Add a network device</h3>
                </div>
                <button
    className="icon-button"
    type="button"
    aria-label="Close registration form"
    onClick={() => setIsFormOpen(false)}
  >
                  <X size={18} aria-hidden="true" />
                </button>
              </div>
              <form id="device-registration-form" className="device-form" onSubmit={handleSubmit}>
                <label className="filter-field">
                  <span>Device ID</span>
                  <input
    required
    value={form.device_id}
    onChange={(event) => setForm({ ...form, device_id: event.target.value })}
    placeholder="RTR-101"
  />
                </label>
                <label className="filter-field">
                  <span>Name</span>
                  <input
    required
    value={form.name}
    onChange={(event) => setForm({ ...form, name: event.target.value })}
    placeholder="Branch Router"
  />
                </label>
                <label className="filter-field">
                  <span>Device Type</span>
                  <select
    value={form.device_type}
    onChange={(event) => setForm({ ...form, device_type: event.target.value })}
  >
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label className="filter-field">
                  <span>IP Address</span>
                  <input
    required
    inputMode="decimal"
    value={form.ip_address}
    onChange={(event) => setForm({ ...form, ip_address: event.target.value })}
    placeholder="192.168.1.10"
  />
                </label>
                <label className="filter-field">
                  <span>Initial Status</span>
                  <select
    value={form.status}
    onChange={(event) => setForm({ ...form, status: event.target.value })}
  >
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
                <div className="device-form__actions">
                  {formError && <p className="form-message form-message--error" role="alert">{formError}</p>}
                  <button className="button button--primary" type="submit" disabled={isSubmitting}>
                    {isSubmitting ? "Adding device..." : "Register Device"}
                  </button>
                </div>
              </form>
            </section>}

          {isLoading && devices === null && <div className="loading-state" role="status" aria-live="polite">
              <span className="loading-state__pulse" aria-hidden="true" />
              <p>Loading devices...</p>
            </div>}
          {isLoading && devices !== null && !error && <p className="updating-state" role="status">Updating device results...</p>}

          {error && <div className="error-state" role="alert">
              <WifiOff size={24} strokeWidth={1.8} aria-hidden="true" />
              <div>
                <h3>Unable to load devices</h3>
                <p>{error}</p>
              </div>
            </div>}

          {devices !== null && !error && <DeviceTable devices={devices} isFiltered={hasFilters} />}
        </section>
      </main>
    </div>;
}
