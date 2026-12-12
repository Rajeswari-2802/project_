import { useState } from "react"
import client from "../api/client.js"
import { readableError, usePoll } from "../lib/usePoll.js"
import { canDo, clock, timeAgo } from "../lib/status.js"
import { useAuth } from "../context/AuthContext.jsx"
import StatusPill from "./StatusPill.jsx"

// Start/stop a labelled recording session (Step 10 protocol in docs/evaluation.md).
// Every window received while a recording runs is labelled for the dataset export.
export default function RecordingPanel({ machineId }) {
  const { user } = useAuth()
  const recs = usePoll(`/api/recordings${machineId ? `?machine_id=${machineId}` : ""}`, 3000)
  const labels = usePoll("/api/recordings/labels", 0)
  const [label, setLabel] = useState("NORMAL")
  const [notes, setNotes] = useState("")
  const [err, setErr] = useState(null)
  const running = (recs.data || []).find((r) => r.active && (!machineId || r.machine_id === machineId))
  const allowed = canDo(user, "record")

  const start = async () => {
    setErr(null)
    try { await client.post("/api/recordings/start", { machine_id: machineId, label, notes: notes || null }); setNotes(""); recs.reload() }
    catch (e) { setErr(readableError(e)) }
  }
  const stop = async (rid) => {
    setErr(null)
    try { await client.post(`/api/recordings/${rid}/stop`); recs.reload() }
    catch (e) { setErr(readableError(e)) }
  }

  return (
    <div>
      {machineId && allowed && (
        running ? (
          <div className="flex flex-wrap items-center gap-3 mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-pulse" />
            <span className="text-sm text-rose-100">Recording <b>{running.label}</b> since {clock(running.started_at)} · {running.windows} windows ({running.real_windows} REAL)</span>
            <button className="btn-primary !py-1 ml-auto" onClick={() => stop(running.recording_id)}>Stop recording</button>
          </div>
        ) : (
          <div className="flex flex-wrap items-end gap-3 mb-4">
            <label className="text-sm">
              <div className="label mb-1">Label</div>
              <select value={label} onChange={(e) => setLabel(e.target.value)} className="bg-ink border border-edge rounded-lg px-3 py-2 text-slate-100">
                {(labels.data || ["NORMAL"]).map((l) => <option key={l}>{l}</option>)}
              </select>
            </label>
            <label className="text-sm flex-1 min-w-48">
              <div className="label mb-1">Notes (what was done)</div>
              <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. 5 g clip on fan blade"
                className="w-full bg-ink border border-edge rounded-lg px-3 py-2 text-slate-100" />
            </label>
            <button className="btn-primary" onClick={start}>Start recording</button>
          </div>
        )
      )}
      {err && <div className="text-sm text-rose-300 mb-2">{err}</div>}
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-slate-500">
            {!machineId && <th className="py-1 pr-3 font-normal">Machine</th>}
            <th className="py-1 pr-3 font-normal">Label</th><th className="py-1 pr-3 font-normal">Started</th>
            <th className="py-1 pr-3 font-normal">Windows</th><th className="py-1 pr-3 font-normal">Notes</th><th />
          </tr>
        </thead>
        <tbody className="divide-y divide-edge">
          {(recs.data || []).slice(0, 15).map((r) => (
            <tr key={r.recording_id}>
              {!machineId && <td className="py-2 pr-3 text-slate-300">{r.machine_id}</td>}
              <td className="py-2 pr-3 text-slate-200">{r.label}</td>
              <td className="py-2 pr-3 text-slate-400">{timeAgo(r.started_at)}</td>
              <td className="py-2 pr-3 text-slate-300 tabular-nums">{r.windows} <span className="text-slate-500">({r.real_windows} REAL)</span></td>
              <td className="py-2 pr-3 text-slate-400">{r.notes || ""}</td>
              <td className="py-2 text-right">
                {r.active ? (allowed && !machineId ? <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => stop(r.recording_id)}>Stop</button> : <StatusPill tone="bad">recording</StatusPill>) : <span className="text-xs text-slate-500">done</span>}
              </td>
            </tr>
          ))}
          {(recs.data || []).length === 0 && <tr><td colSpan={6} className="py-2 text-slate-500">No recordings yet.</td></tr>}
        </tbody>
      </table>
    </div>
  )
}
