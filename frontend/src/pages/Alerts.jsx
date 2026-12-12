import { useState } from "react"
import { usePoll } from "../lib/usePoll.js"
import ErrorNote from "../components/ErrorNote.jsx"
import AlertList from "../components/AlertList.jsx"

export default function Alerts() {
  const [activeOnly, setActiveOnly] = useState(true)
  const r = usePoll(`/api/alerts?limit=200${activeOnly ? "&active_only=true" : ""}`, 5000)
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-1">Alerts</h1>
      <p className="text-sm text-slate-400 mb-4">
        One open alert per machine. It escalates instead of repeating. Click an alert to see what was measured and what to check.
      </p>
      <div className="flex gap-2 mb-4">
        {[[true, "Open"], [false, "All"]].map(([v, l]) => (
          <button key={l} onClick={() => setActiveOnly(v)}
            className={`px-3 py-1 rounded-md text-sm border ${activeOnly === v ? "border-cyan-500/50 text-cyan-300 bg-cyan-500/10" : "border-edge text-slate-400"}`}>{l}</button>
        ))}
      </div>
      <ErrorNote error={r.error} />
      <div className="card"><AlertList alerts={r.data} onChange={r.reload} /></div>
    </div>
  )
}
