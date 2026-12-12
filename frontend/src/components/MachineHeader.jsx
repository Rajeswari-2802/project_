import { Link, useParams } from "react-router-dom"
import { ArrowLeft } from "lucide-react"
import MachineTabs from "./MachineTabs.jsx"
import StatusPill from "./StatusPill.jsx"
import DemoBadge from "./DemoBadge.jsx"
import ErrorNote from "./ErrorNote.jsx"
import { usePoll } from "../lib/usePoll.js"
import { CONNECTION, statusInfo, timeAgo } from "../lib/status.js"

// Header shared by every machine tab: status, edge-device connection and DEMO/REAL source.
export default function MachineHeader({ title }) {
  const { id } = useParams()
  const latest = usePoll(`/api/health/machine/${id}/latest`, 2000)
  const conn = usePoll(`/api/telemetry/machine/${id}/status`, 2000)
  const st = statusInfo(latest.data?.status)
  const c = CONNECTION[conn.data?.connection] || { tone: "muted", text: conn.data?.connection || "…" }
  return (
    <div>
      <div className="flex flex-wrap items-center gap-3 mb-1">
        <Link to="/machines" className="text-slate-400 hover:text-white" aria-label="Back to machines">
          <ArrowLeft size={18} />
        </Link>
        <h1 className="text-2xl font-semibold text-white">{id}</h1>
        {latest.data && <StatusPill tone={st.tone} title={st.help}>{st.text}</StatusPill>}
        <StatusPill tone={c.tone}>Edge device: {c.text}</StatusPill>
        <DemoBadge mode={conn.data?.mode} />
      </div>
      <div className="text-xs text-slate-500 mb-4 ml-8">
        {title}
        {conn.data?.device_id && <> · {conn.data.device_id} · last data {timeAgo(conn.data.last_seen_at)}</>}
      </div>
      <ErrorNote error={latest.error || conn.error} />
      <MachineTabs />
    </div>
  )
}
