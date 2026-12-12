import { useState } from "react"
import { useParams } from "react-router-dom"
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { usePoll } from "../lib/usePoll.js"
import { fmt, useSpec } from "../lib/spec.js"
import { clock } from "../lib/status.js"
import MachineHeader from "../components/MachineHeader.jsx"

const RANGES = [10, 30, 60]

// Trends tab: the 17 features over the last N minutes, with the learned
// baseline mean for the current operating state as a dashed line.
export default function LiveSignals() {
  const { id } = useParams()
  const spec = useSpec()
  const [minutes, setMinutes] = useState(10)
  const hist = usePoll(`/api/telemetry/machine/${id}?minutes=${minutes}&limit=2000`, 4000)
  const latest = usePoll(`/api/health/machine/${id}/latest`, 4000)
  const base = usePoll(`/api/health/machine/${id}/baseline`, 10000)
  const state = latest.data?.operating_state
  const means = base.data?.states.find((s) => s.operating_state === state)?.means || {}
  const rows = (hist.data || []).map((r) => ({ t: clock(r.window_end), ...r.features }))

  return (
    <div>
      <MachineHeader title="Feature trends" />
      <div className="flex items-center gap-2 mb-4">
        <span className="text-sm text-slate-400 mr-2">Last</span>
        {RANGES.map((m) => (
          <button key={m} onClick={() => setMinutes(m)}
            className={`px-3 py-1 rounded-md text-sm border ${m === minutes ? "border-cyan-500/50 text-cyan-300 bg-cyan-500/10" : "border-edge text-slate-400 hover:text-slate-200"}`}>
            {m} min
          </button>
        ))}
        <span className="text-xs text-slate-500 ml-4">{rows.length} windows · dashed line = normal {state || ""} baseline</span>
      </div>

      {rows.length === 0 && !hist.loading && <div className="card text-sm text-slate-400">No data in this time range.</div>}

      {spec && rows.length > 0 && spec.modalities.map((mod) => (
        <div key={mod} className="mb-6">
          <div className="label mb-2 capitalize">{mod} <span className="normal-case text-slate-500">· {spec.sensors[mod]}</span></div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {spec.definitions.filter((d) => d.modality === mod).map((d) => (
              <div key={d.name} className="card !p-3">
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-300">{d.label}{d.unit && <span className="text-slate-500"> ({d.unit})</span>}</span>
                  <span className="text-white tabular-nums">{fmt(rows[rows.length - 1]?.[d.name])}</span>
                </div>
                <ResponsiveContainer width="100%" height={110}>
                  <LineChart data={rows} margin={{ top: 4, right: 4, bottom: 0, left: -18 }}>
                    <CartesianGrid stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="t" hide />
                    <YAxis tick={{ fontSize: 10, fill: "#64748b" }} domain={["auto", "auto"]} tickFormatter={(v) => fmt(v, 2)} width={50} />
                    <Tooltip contentStyle={{ background: "#0b1220", border: "1px solid #1e293b", fontSize: 12 }}
                      formatter={(v) => [fmt(v, 4), d.label]} labelStyle={{ color: "#94a3b8" }} />
                    {means[d.name] !== undefined && (
                      <ReferenceLine y={means[d.name]} stroke="#38bdf8" strokeDasharray="4 4" ifOverflow="extendDomain" />
                    )}
                    <Line type="monotone" dataKey={d.name} stroke="#22d3ee" dot={false} strokeWidth={1.5} isAnimationActive={false} connectNulls={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
