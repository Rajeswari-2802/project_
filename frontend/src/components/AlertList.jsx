import { useState } from "react"
import { Link } from "react-router-dom"
import client from "../api/client.js"
import { readableError } from "../lib/usePoll.js"
import { canDo, SEVERITY_TONE, timeAgo } from "../lib/status.js"
import { useAuth } from "../context/AuthContext.jsx"
import StatusPill from "./StatusPill.jsx"

const STATUS_TONE = { NEW: "bad", ACKNOWLEDGED: "warn", RESOLVED: "good" }

// Alert rows with acknowledge / resolve. Operators may only acknowledge (enforced by the backend too).
export default function AlertList({ alerts, onChange, showMachine = true }) {
  const { user } = useAuth()
  const [open, setOpen] = useState(null)
  const [err, setErr] = useState(null)

  const update = async (a, status) => {
    setErr(null)
    try {
      await client.patch(`/api/alerts/${a.alert_id}`, { status })
      onChange?.()
    } catch (e) {
      setErr(readableError(e))
    }
  }

  if (!alerts?.length) return <div className="text-sm text-slate-500">No alerts.</div>
  return (
    <div>
      {err && <div className="text-sm text-rose-300 mb-2">{err}</div>}
      <ul className="divide-y divide-edge">
        {alerts.map((a) => {
          const ev = a.evidence || {}
          const engine = ev.source && String(ev.source).includes("engine")
          return (
            <li key={a.alert_id} className="py-3">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill tone={SEVERITY_TONE[a.severity] || "muted"}>{a.severity}</StatusPill>
                {showMachine && <Link to={`/machines/${a.machine_id}`} className="text-slate-400 text-sm hover:text-white">{a.machine_id}</Link>}
                <button onClick={() => setOpen(open === a.alert_id ? null : a.alert_id)} className="text-left text-slate-100 text-sm hover:text-white">
                  {a.title}
                </button>
                <span className="text-xs text-slate-500">{timeAgo(a.timestamp)}</span>
                {!engine && <span className="text-[10px] text-slate-500 border border-edge rounded px-1">sample / manual</span>}
                <span className="ml-auto flex items-center gap-2">
                  <StatusPill tone={STATUS_TONE[a.status] || "muted"}>{a.status}</StatusPill>
                  {a.status === "NEW" && canDo(user, "ackAlert") && (
                    <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => update(a, "ACKNOWLEDGED")}>Acknowledge</button>
                  )}
                  {a.status !== "RESOLVED" && canDo(user, "resolveAlert") && (
                    <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => update(a, "RESOLVED")}>Resolve</button>
                  )}
                </span>
              </div>
              {open === a.alert_id && (
                <div className="mt-3 ml-1 grid gap-3 md:grid-cols-3 text-sm">
                  <div>
                    <div className="label mb-1">Observed</div>
                    <div className="text-slate-200">{a.message}</div>
                    {ev.anomaly_score != null && <div className="text-xs text-slate-500 mt-1">Anomaly score {ev.anomaly_score} · {ev.operating_state}</div>}
                  </div>
                  <div>
                    <div className="label mb-1">Possible causes</div>
                    <ul className="list-disc ml-4 text-slate-300 space-y-1">
                      {(ev.possible_causes || []).map((c) => <li key={c}>{c}</li>)}
                    </ul>
                  </div>
                  <div>
                    <div className="label mb-1">Suggested inspection</div>
                    <div className="text-slate-300">{a.recommended_action || "—"}</div>
                    {a.note && <div className="text-xs text-slate-500 mt-2">Note: {a.note}</div>}
                  </div>
                </div>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}
