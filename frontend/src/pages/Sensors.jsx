import { useState } from "react"
import { usePoll } from "../lib/usePoll.js"
import { useSpec } from "../lib/spec.js"
import { CONNECTION, timeAgo } from "../lib/status.js"
import StatusPill from "../components/StatusPill.jsx"
import ErrorNote from "../components/ErrorNote.jsx"

const QUALITY_TONE = { OK: "good", MISSING: "warn", ERROR: "bad", DISCONNECTED: "bad" }

// Sensor health per machine: the live data quality the ESP32 reports, plus the registered sensors.
export default function Sensors() {
  const spec = useSpec()
  const ov = usePoll("/api/health/overview", 3000)
  const machines = ov.data?.machines || []
  const [sel, setSel] = useState(null)
  const id = sel || machines[0]?.machine_id
  const reg = usePoll(id ? `/api/sensors?machine_id=${id}` : null, 10000)
  const m = machines.find((x) => x.machine_id === id)
  const conn = CONNECTION[m?.connection?.connection] || { tone: "muted", text: "—" }

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">Sensors</h1>
      <ErrorNote error={ov.error} />
      <div className="flex flex-wrap gap-2 mb-4">
        {machines.map((x) => (
          <button key={x.machine_id} onClick={() => setSel(x.machine_id)}
            className={`px-3 py-1 rounded-md text-sm border ${x.machine_id === id ? "border-cyan-500/50 text-cyan-300 bg-cyan-500/10" : "border-edge text-slate-400"}`}>{x.machine_id}</button>
        ))}
      </div>
      {m && (
        <>
          <div className="card mb-4 flex flex-wrap items-center gap-4">
            <div className="label">Edge device</div>
            <span className="text-slate-200">{m.connection?.device_id || "none registered"}</span>
            <StatusPill tone={conn.tone}>{conn.text}</StatusPill>
            <span className="text-sm text-slate-400">last data {timeAgo(m.connection?.last_seen_at)}</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 mb-4">
            {(spec?.modalities || []).map((mod) => {
              const q = m.connection?.sensor_quality?.[mod]
              return (
                <div key={mod} className="card">
                  <div className="flex justify-between items-center">
                    <span className="text-slate-200 capitalize">{mod}</span>
                    <StatusPill tone={QUALITY_TONE[q] || "muted"}>{q || "no data"}</StatusPill>
                  </div>
                  <div className="text-xs text-slate-500 mt-1">{spec.sensors[mod]}</div>
                  <div className="text-xs text-slate-500 mt-2">
                    {spec.definitions.filter((d) => d.modality === mod).length} features
                  </div>
                </div>
              )
            })}
          </div>
          <div className="card overflow-x-auto">
            <div className="label mb-2">Registered sensors</div>
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs text-slate-500">
                <th className="py-1 font-normal">Sensor ID</th><th className="py-1 font-normal">Type</th><th className="py-1 font-normal">Location</th>
                <th className="py-1 font-normal">Sampling</th><th className="py-1 font-normal">Calibration</th>
              </tr></thead>
              <tbody className="divide-y divide-edge">
                {(reg.data || []).map((s) => (
                  <tr key={s.sensor_id}>
                    <td className="py-2 pr-4 text-slate-200">{s.sensor_id}</td>
                    <td className="py-2 pr-4 text-slate-300 capitalize">{s.sensor_type}</td>
                    <td className="py-2 pr-4 text-slate-400">{s.location}</td>
                    <td className="py-2 pr-4 text-slate-400">{s.sampling_rate_hz} Hz</td>
                    <td className="py-2 pr-4 text-slate-400">{s.calibration_status}</td>
                  </tr>
                ))}
                {(reg.data || []).length === 0 && <tr><td colSpan={5} className="py-2 pr-4 text-slate-500">No sensors registered.</td></tr>}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
