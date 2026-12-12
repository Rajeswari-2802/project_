import { useParams } from "react-router-dom"
import { Bar, BarChart, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { usePoll } from "../lib/usePoll.js"
import { fmt, useEngineConfig, useSpec } from "../lib/spec.js"
import { statusInfo, TONE_TEXT } from "../lib/status.js"
import MachineHeader from "../components/MachineHeader.jsx"

// Explanation tab (Paper 2, Section VII-B). Three parts are kept apart on purpose:
// what was MEASURED, what it MAY mean, and what to CHECK.
export default function AIAnalysis() {
  const { id } = useParams()
  const spec = useSpec()
  const cfg = useEngineConfig()
  const latest = usePoll(`/api/health/machine/${id}/latest`, 2000)
  const a = latest.data
  const ex = a?.explanation || {}
  const st = statusInfo(a?.status)
  const flag = cfg?.thresholds.sensor_agrees ?? 3
  const zRows = Object.entries(a?.z_scores || {})
    .filter(([, v]) => v != null)
    .map(([k, v]) => ({ name: spec?.byName[k]?.label || k, z: Number(v.toFixed(2)) }))
    .sort((x, y) => Math.abs(y.z) - Math.abs(x.z))
  const modRows = Object.entries(a?.modality_scores || {}).map(([k, v]) => ({ name: k, score: v == null ? 0 : Number(v.toFixed(2)) }))

  return (
    <div>
      <MachineHeader title="Explainable condition output" />
      {a && (
        <>
          <div className="card mb-4">
            <div className="flex flex-wrap items-baseline gap-3">
              <span className={`text-lg font-semibold ${TONE_TEXT[st.tone]}`}>{st.text}</span>
              <span className="text-sm text-slate-400">anomaly score {fmt(a.anomaly_score)} · {a.operating_state} · persistence {a.persistence}</span>
            </div>
            {!ex.observed && <p className="text-sm text-slate-400 mt-2">{st.help} Nothing needs explaining right now.</p>}
          </div>

          {ex.observed && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-4">
              <div className="card">
                <div className="label mb-2">1 · Observed (measured)</div>
                <ul className="list-disc ml-4 text-sm text-slate-200 space-y-2">{ex.observed.map((o) => <li key={o}>{o}</li>)}</ul>
              </div>
              <div className="card">
                <div className="label mb-2">2 · Possible causes (not a diagnosis)</div>
                <ul className="list-disc ml-4 text-sm text-slate-300 space-y-2">{(ex.possible_causes || []).map((o) => <li key={o}>{o}</li>)}</ul>
              </div>
              <div className="card">
                <div className="label mb-2">3 · Suggested inspection</div>
                <ul className="list-disc ml-4 text-sm text-slate-300 space-y-2">{(ex.suggested_inspection || []).map((o) => <li key={o}>{o}</li>)}</ul>
              </div>
              {ex.note && <p className="lg:col-span-3 text-xs text-slate-500">{ex.note}</p>}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="card lg:col-span-2">
              <div className="label mb-2">Deviation of every feature from normal (z-score)</div>
              {zRows.length === 0 ? (
                <div className="text-sm text-slate-500">Available once this state's baseline is ready.</div>
              ) : (
                <ResponsiveContainer width="100%" height={Math.max(200, zRows.length * 22)}>
                  <BarChart data={zRows} layout="vertical" margin={{ left: 40, right: 10 }}>
                    <XAxis type="number" tick={{ fontSize: 10, fill: "#64748b" }} />
                    <YAxis type="category" dataKey="name" width={150} interval={0} tick={{ fontSize: 11, fill: "#cbd5e1" }} />
                    <Tooltip contentStyle={{ background: "#0b1220", border: "1px solid #1e293b", fontSize: 12 }} />
                    <ReferenceLine x={flag} stroke="#f59e0b" strokeDasharray="3 3" />
                    <ReferenceLine x={-flag} stroke="#f59e0b" strokeDasharray="3 3" />
                    <ReferenceLine x={0} stroke="#475569" />
                    <Bar dataKey="z" isAnimationActive={false}>
                      {zRows.map((r) => <Cell key={r.name} fill={Math.abs(r.z) >= flag ? "#f59e0b" : "#22d3ee"} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
            <div className="card">
              <div className="label mb-2">Per-sensor deviation score</div>
              {modRows.length === 0 ? <div className="text-sm text-slate-500">—</div> : (
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={modRows}>
                    <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#cbd5e1" }} />
                    <YAxis tick={{ fontSize: 10, fill: "#64748b" }} />
                    <Tooltip contentStyle={{ background: "#0b1220", border: "1px solid #1e293b", fontSize: 12 }} />
                    <ReferenceLine y={flag} stroke="#f59e0b" strokeDasharray="3 3" />
                    <Bar dataKey="score" isAnimationActive={false}>
                      {modRows.map((r) => <Cell key={r.name} fill={r.score >= flag ? "#f59e0b" : "#22d3ee"} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
              <p className="text-xs text-slate-500 mt-2">Anomaly score = the largest of these. Dashed line: a sensor "agrees" there is a deviation.</p>
              <p className="text-[11px] text-slate-600 mt-3">Engine {a.engine_version} · baseline v{a.baseline_version ?? "—"}</p>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
