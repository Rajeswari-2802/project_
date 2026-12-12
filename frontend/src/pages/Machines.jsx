import { Link } from "react-router-dom"
import { usePoll } from "../lib/usePoll.js"
import { CONNECTION, statusInfo, timeAgo, TONE_TEXT } from "../lib/status.js"
import { fmt } from "../lib/spec.js"
import StatusPill from "../components/StatusPill.jsx"
import DemoBadge from "../components/DemoBadge.jsx"
import ErrorNote from "../components/ErrorNote.jsx"
import HealthRing from "../components/HealthRing.jsx"

export default function Machines() {
  const ov = usePoll("/api/health/overview", 3000)
  const machines = ov.data?.machines || []
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-6">Machines</h1>
      <ErrorNote error={ov.error} />
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {machines.map((m) => {
          const c = m.condition
          const st = statusInfo(c?.status)
          const conn = CONNECTION[m.connection?.connection] || { tone: "muted", text: "—" }
          return (
            <Link key={m.machine_id} to={`/machines/${m.machine_id}`} className="card hover:border-cyan-500/40 transition">
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-lg font-semibold text-white">{m.machine_id}<DemoBadge mode={m.connection?.mode} /></div>
                  <div className="text-xs text-slate-500">{m.machine_type} · {m.location}</div>
                </div>
                <StatusPill tone={conn.tone}>{conn.text}</StatusPill>
              </div>
              <div className="flex items-center gap-5 mt-4">
                <HealthRing score={c?.health_indicator} size={96} />
                <dl className="text-sm space-y-1">
                  <div><dt className="inline text-slate-500">Condition: </dt><dd className={`inline ${TONE_TEXT[st.tone]}`}>{st.text}</dd></div>
                  <div><dt className="inline text-slate-500">State: </dt><dd className="inline text-slate-200">{c?.operating_state || "—"}</dd></div>
                  <div><dt className="inline text-slate-500">Anomaly score: </dt><dd className="inline text-slate-200">{fmt(c?.anomaly_score)}</dd></div>
                  <div><dt className="inline text-slate-500">Last data: </dt><dd className="inline text-slate-200">{timeAgo(m.connection?.last_seen_at)}</dd></div>
                </dl>
              </div>
            </Link>
          )
        })}
      </div>
    </div>
  )
}
