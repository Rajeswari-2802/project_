import { useState } from "react"
import { useParams } from "react-router-dom"
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { usePoll } from "../lib/usePoll.js"
import { fmt, useEngineConfig } from "../lib/spec.js"
import { clock, statusInfo, TONE_DOT, TONE_TEXT } from "../lib/status.js"
import MachineHeader from "../components/MachineHeader.jsx"

const RANGES = [10, 60, 240, 1440]

export default function History() {
  const { id } = useParams()
  const cfg = useEngineConfig()
  const [minutes, setMinutes] = useState(60)
  const h = usePoll(`/api/health/machine/${id}/history?minutes=${minutes}&limit=5000`, 5000)
  const rows = (h.data || []).map((a) => ({ ...a, t: clock(a.timestamp) }))
  const counts = rows.reduce((m, r) => ({ ...m, [r.status]: (m[r.status] || 0) + 1 }), {})
  const t = cfg?.thresholds

  return (
    <div>
      <MachineHeader title="History" />
      <div className="flex items-center gap-2 mb-4">
        <span className="text-sm text-slate-400 mr-2">Last</span>
        {RANGES.map((m) => (
          <button key={m} onClick={() => setMinutes(m)}
            className={`px-3 py-1 rounded-md text-sm border ${m === minutes ? "border-cyan-500/50 text-cyan-300 bg-cyan-500/10" : "border-edge text-slate-400"}`}>
            {m < 60 ? `${m} min` : `${m / 60} h`}
          </button>
        ))}
      </div>

      <div className="card mb-4">
        <div className="label mb-2">Anomaly score and health indicator</div>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={rows} margin={{ right: 10 }}>
            <CartesianGrid stroke="#1e293b" vertical={false} />
            <XAxis dataKey="t" tick={{ fontSize: 10, fill: "#64748b" }} minTickGap={40} />
            <YAxis yAxisId="a" tick={{ fontSize: 10, fill: "#64748b" }} domain={[0, (max) => Math.max(10, Math.ceil(max))]} />
            <YAxis yAxisId="h" orientation="right" domain={[0, 100]} tick={{ fontSize: 10, fill: "#64748b" }} />
            <Tooltip contentStyle={{ background: "#0b1220", border: "1px solid #1e293b", fontSize: 12 }} formatter={(v, n) => [fmt(v), n]} />
            {t && <ReferenceLine yAxisId="a" y={t.warning} stroke="#f59e0b" strokeDasharray="3 3" />}
            {t && <ReferenceLine yAxisId="a" y={t.critical} stroke="#f43f5e" strokeDasharray="3 3" />}
            <Line yAxisId="a" dataKey="anomaly_score" name="Anomaly score" stroke="#f59e0b" dot={false} isAnimationActive={false} />
            <Line yAxisId="h" dataKey="health_indicator" name="Health indicator" stroke="#34d399" dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
        <div className="flex flex-wrap gap-4 mt-2 text-xs">
          {Object.entries(counts).map(([s, n]) => {
            const si = statusInfo(s)
            return <span key={s} className="flex items-center gap-1.5 text-slate-400"><span className={`w-2 h-2 rounded-full ${TONE_DOT[si.tone]}`} />{si.text}: {n}</span>
          })}
        </div>
      </div>

      <div className="card overflow-x-auto">
        <div className="label mb-2">Recent assessments</div>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-slate-500">
            <th className="py-1 pr-4 font-normal">Time</th><th className="py-1 pr-4 font-normal">State</th><th className="py-1 pr-4 font-normal">Condition</th>
            <th className="py-1 pr-4 font-normal text-right">Anomaly</th><th className="py-1 pr-4 font-normal text-right">Health</th>
            <th className="py-1 pr-4 font-normal">Persistence</th><th className="py-1 pr-4 font-normal">Sensors agreeing</th>
          </tr></thead>
          <tbody className="divide-y divide-edge">
            {rows.slice(-25).reverse().map((r) => {
              const si = statusInfo(r.status)
              return (
                <tr key={r.assessment_id}>
                  <td className="py-1.5 pr-4 text-slate-400 tabular-nums">{r.t}</td>
                  <td className="py-1.5 pr-4 text-slate-300">{r.operating_state}{!r.state_stable && "*"}</td>
                  <td className={`py-1.5 ${TONE_TEXT[si.tone]}`}>{si.text}</td>
                  <td className="py-1.5 pr-4 text-right tabular-nums text-slate-200">{fmt(r.anomaly_score)}</td>
                  <td className="py-1.5 pr-4 text-right tabular-nums text-slate-200">{r.health_indicator == null ? "—" : Math.round(r.health_indicator)}</td>
                  <td className="py-1.5 pr-4 text-slate-300">{r.persistence}</td>
                  <td className="py-1.5 pr-4 text-slate-400">{(r.agreeing_modalities || []).join(", ") || "—"}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <p className="text-xs text-slate-500 mt-2">* state changing: the window is not scored.</p>
      </div>
    </div>
  )
}
