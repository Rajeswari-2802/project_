import { useState } from "react"
import { useParams } from "react-router-dom"
import client from "../api/client.js"
import { readableError, usePoll } from "../lib/usePoll.js"
import { canDo, timeAgo } from "../lib/status.js"
import { useAuth } from "../context/AuthContext.jsx"
import MachineHeader from "../components/MachineHeader.jsx"
import AlertList from "../components/AlertList.jsx"
import RecordingPanel from "../components/RecordingPanel.jsx"
import StatusPill from "../components/StatusPill.jsx"

export default function Maintenance() {
  const { id } = useParams()
  const { user } = useAuth()
  const latest = usePoll(`/api/health/machine/${id}/latest`, 3000)
  const alerts = usePoll(`/api/alerts?machine_id=${id}&limit=20`, 5000)
  const base = usePoll(`/api/health/machine/${id}/baseline`, 5000)
  const [msg, setMsg] = useState(null)
  const inspect = latest.data?.explanation?.suggested_inspection || []

  const reset = async () => {
    if (!window.confirm(`Reset the learned baseline of ${id}?\n\nDo this only after maintenance or after moving a sensor. The machine must then re-learn its normal behaviour before it can be assessed.`)) return
    try { const r = await client.post(`/api/health/machine/${id}/baseline/reset`); setMsg(r.data.message); base.reload() }
    catch (e) { setMsg(readableError(e)) }
  }

  return (
    <div>
      <MachineHeader title="Maintenance" />
      <div className="card mb-4">
        <div className="label mb-2">Recommended action now</div>
        {inspect.length ? (
          <ul className="list-disc ml-5 text-sm text-slate-200 space-y-1">{inspect.map((s) => <li key={s}>{s}</li>)}</ul>
        ) : (
          <div className="text-sm text-slate-400">No inspection suggested. The machine is within its normal behaviour, or still learning it.</div>
        )}
      </div>

      <div className="card mb-4">
        <div className="label mb-2">Alerts for {id}</div>
        <AlertList alerts={alerts.data} onChange={alerts.reload} showMachine={false} />
      </div>

      <div className="card mb-4">
        <div className="flex items-center justify-between mb-3">
          <div className="label">Learned baseline (machine-specific normal)</div>
          {canDo(user, "resetBaseline") && <button className="btn-ghost !py-1 text-sm" onClick={reset}>Reset baseline</button>}
        </div>
        {msg && <div className="text-sm text-sky-300 mb-2">{msg}</div>}
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-slate-500">
            <th className="py-1 pr-4 font-normal">State</th><th className="py-1 pr-4 font-normal">Status</th><th className="py-1 pr-4 font-normal">Windows</th>
            <th className="py-1 pr-4 font-normal">Version</th><th className="py-1 pr-4 font-normal">Updated</th>
          </tr></thead>
          <tbody className="divide-y divide-edge">
            {(base.data?.states || []).map((s) => (
              <tr key={s.operating_state}>
                <td className="py-2 pr-4 text-slate-200">{s.operating_state}</td>
                <td className="py-2"><StatusPill tone={s.status === "READY" ? "good" : s.status === "LEARNING" ? "info" : "muted"}>{s.status}</StatusPill></td>
                <td className="py-2 pr-4 text-slate-300 tabular-nums">{s.samples} / {s.needed}</td>
                <td className="py-2 pr-4 text-slate-400">v{s.version}</td>
                <td className="py-2 pr-4 text-slate-400">{timeAgo(s.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <div className="label mb-3">Labelled recordings (for the real-data evaluation)</div>
        <RecordingPanel machineId={id} />
      </div>
    </div>
  )
}
