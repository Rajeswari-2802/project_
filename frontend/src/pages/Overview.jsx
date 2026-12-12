import { Link } from "react-router-dom"
import { AlertTriangle } from "lucide-react"
import { usePoll } from "../lib/usePoll.js"
import { CONNECTION, SEVERITY_TONE, TONE_DOT, TONE_TEXT, statusInfo, timeAgo } from "../lib/status.js"
import { fmt } from "../lib/spec.js"
import StatCard from "../components/StatCard.jsx"
import StatusPill from "../components/StatusPill.jsx"
import DemoBadge from "../components/DemoBadge.jsx"
import ErrorNote from "../components/ErrorNote.jsx"

// Factory overview: every number comes from GET /api/health/overview (the Paper 2 engine).
export default function Overview() {
  const ov = usePoll("/api/health/overview", 2000)
  const alerts = usePoll("/api/alerts?active_only=true&limit=5", 5000)
  const s = ov.data?.summary
  const machines = ov.data?.machines || []
  const modes = [...new Set(machines.map((m) => m.connection?.mode).filter(Boolean))]

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-1">
        Factory Overview {modes.map((m) => <DemoBadge key={m} mode={m} />)}
      </h1>
      <p className="text-sm text-slate-400 mb-6">
        Each machine is compared with its own learned normal behaviour, per operating state. Updates every 2 s.
      </p>
      <ErrorNote error={ov.error} />

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
        <StatCard label="Machines" value={s ? s.total : "—"} hint={s ? `${s.online} online` : ""} />
        <StatCard label="Normal" value={s ? s.normal : "—"} tone="good" />
        <StatCard label="Warning" value={s ? s.warning : "—"} tone="warn" />
        <StatCard label="Abnormal / critical" value={s ? s.abnormal_or_critical : "—"} tone="bad" />
        <StatCard label="Learning baseline" value={s ? s.learning : "—"} hint="Not yet assessable" />
        <StatCard label="Offline / sensor error" value={s ? s.offline_or_delayed + s.sensor_error : "—"} hint="Monitoring problems" />
      </div>

      <div className="card mb-6 overflow-x-auto">
        <div className="label mb-3">Machine status</div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500">
              <th className="py-2 pr-4 font-normal">Machine</th>
              <th className="py-2 pr-4 font-normal">Condition</th>
              <th className="py-2 pr-4 font-normal">Operating state</th>
              <th className="py-2 pr-4 font-normal text-right">Anomaly score</th>
              <th className="py-2 pr-4 font-normal text-right">Health indicator</th>
              <th className="py-2 pr-4 font-normal">Persistence</th>
              <th className="py-2 font-normal">Edge device</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-edge">
            {machines.map((m) => {
              const c = m.condition
              const st = statusInfo(c?.status)
              const conn = CONNECTION[m.connection?.connection] || { tone: "muted", text: "—" }
              const prog = c?.baseline_progress
              return (
                <tr key={m.machine_id} className="hover:bg-slate-800/40">
                  <td className="py-3 pr-4">
                    <Link to={`/machines/${m.machine_id}`} className="flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${TONE_DOT[st.tone]}`} />
                      <span className="font-medium text-white">{m.machine_id}</span>
                      <span className="text-slate-500 text-xs">{m.machine_type} · {m.location}</span>
                    </Link>
                  </td>
                  <td className="py-3 pr-4">
                    <span className={TONE_TEXT[st.tone]} title={st.help}>{st.text}</span>
                    {c?.status === "INSUFFICIENT_DATA" && prog && (
                      <span className="text-xs text-slate-500 ml-2">{prog.samples}/{prog.needed}</span>
                    )}
                  </td>
                  <td className="py-3 pr-4 text-slate-300">
                    {c?.operating_state || "—"}
                    {c && !c.state_stable && <span className="text-xs text-slate-500 ml-1">(changing)</span>}
                  </td>
                  <td className="py-3 pr-4 text-right text-white tabular-nums">{fmt(c?.anomaly_score, 3)}</td>
                  <td className="py-3 pr-4 text-right text-white tabular-nums">
                    {c?.health_indicator == null ? "—" : Math.round(c.health_indicator)}
                  </td>
                  <td className="py-3 pr-4 text-slate-300 tabular-nums">{c?.persistence || "—"}</td>
                  <td className="py-3">
                    <StatusPill tone={conn.tone}>{conn.text}</StatusPill>
                    <span className="text-xs text-slate-500 ml-2">{timeAgo(m.connection?.last_seen_at)}</span>
                  </td>
                </tr>
              )
            })}
            {!ov.loading && machines.length === 0 && !ov.error && (
              <tr><td colSpan={7} className="py-4 text-slate-500">No machines registered for this company.</td></tr>
            )}
          </tbody>
        </table>
        <p className="text-xs text-slate-500 mt-3">
          The health indicator is a prototype score derived from the anomaly score. It is not remaining useful life.
        </p>
      </div>

      <div className="card">
        <div className="label mb-3 flex items-center gap-2"><AlertTriangle size={14} /> Open alerts</div>
        {(alerts.data || []).length === 0 ? (
          <div className="text-slate-500 text-sm">{alerts.error ? alerts.error : "No open alerts."}</div>
        ) : (
          <ul className="divide-y divide-edge">
            {alerts.data.map((a) => (
              <li key={a.alert_id} className="flex items-center justify-between gap-4 py-2 text-sm">
                <Link to={`/machines/${a.machine_id}/ai`} className="text-slate-200 hover:text-white">
                  <span className="text-slate-400 mr-2">{a.machine_id}</span>{a.title}
                </Link>
                <span className="flex items-center gap-3 shrink-0">
                  <StatusPill tone={SEVERITY_TONE[a.severity] || "muted"}>{a.severity}</StatusPill>
                  <span className="text-xs text-slate-500 w-20 text-right">{timeAgo(a.timestamp)}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
        <Link to="/alerts" className="inline-block text-xs text-cyan-300 mt-3 hover:underline">All alerts →</Link>
      </div>
    </div>
  )
}
