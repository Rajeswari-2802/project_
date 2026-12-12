import { Link, useParams } from "react-router-dom"
import { usePoll } from "../lib/usePoll.js"
import { fmt, useEngineConfig, useSpec } from "../lib/spec.js"
import { statusInfo, TONE_TEXT } from "../lib/status.js"
import MachineHeader from "../components/MachineHeader.jsx"
import HealthRing from "../components/HealthRing.jsx"
import ScoreBar from "../components/ScoreBar.jsx"
import StatusPill from "../components/StatusPill.jsx"

const QUALITY_TONE = { OK: "good", MISSING: "warn", ERROR: "bad", DISCONNECTED: "bad" }

// Condition tab (Paper 2 dashboard): operating state, prototype health indicator,
// anomaly score, persistence, per-sensor deviation and data quality.
export default function MachineHealth() {
  const { id } = useParams()
  const spec = useSpec()
  const cfg = useEngineConfig()
  const latest = usePoll(`/api/health/machine/${id}/latest`, 2000)
  const conn = usePoll(`/api/telemetry/machine/${id}/status`, 2000)
  const base = usePoll(`/api/health/machine/${id}/baseline`, 5000)
  const a = latest.data
  const st = statusInfo(a?.status)
  const [pNow, pWin] = (a?.persistence || "0/5").split("/").map(Number)
  const learning = a?.status === "INSUFFICIENT_DATA"

  return (
    <div>
      <MachineHeader title="Condition" />

      {!a && !latest.loading && !latest.error && (
        <div className="card text-slate-400 text-sm">No data has been received from this machine yet.</div>
      )}

      {a && (
        <>
          <div className={`card mb-4 border-l-4 ${learning ? "border-l-sky-400" : ""}`}>
            <div className="flex flex-wrap items-baseline gap-3">
              <span className={`text-xl font-semibold ${TONE_TEXT[st.tone]}`}>{st.text}</span>
              <span className="text-sm text-slate-400">{st.help}</span>
            </div>
            {a.explanation?.observed?.length > 0 && (
              <ul className="mt-3 text-sm text-slate-200 list-disc ml-5 space-y-1">
                {a.explanation.observed.map((o) => <li key={o}>{o}</li>)}
              </ul>
            )}
            {a.explanation?.observed?.length > 0 && (
              <Link to={`/machines/${id}/ai`} className="inline-block mt-3 text-sm text-cyan-300 hover:underline">
                Possible causes and what to inspect →
              </Link>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 mb-4">
            <div className="card">
              <div className="label">Operating state</div>
              <div className="text-2xl font-semibold text-white mt-2">{a.operating_state || "—"}</div>
              <div className="text-xs text-slate-500 mt-1">
                {a.state_stable ? "Stable" : "Changing — windows are not scored during a state change"}
              </div>
              {cfg && (
                <div className="text-[11px] text-slate-500 mt-3">
                  From current RMS: off &lt; {cfg.operating_state_current_a.off_below} A, idle &lt; {cfg.operating_state_current_a.idle_below} A,
                  high load ≥ {cfg.operating_state_current_a.high_load_from} A
                </div>
              )}
            </div>

            <div className="card flex flex-col items-center">
              <div className="label self-start">Prototype health indicator</div>
              <div className="mt-2"><HealthRing score={a.health_indicator} size={120} /></div>
              <div className="text-[11px] text-slate-500 mt-1 text-center">Derived from the anomaly score. Not remaining life.</div>
            </div>

            <div className="card">
              <div className="label">Anomaly score</div>
              <div className="text-3xl font-semibold text-white mt-2 tabular-nums">{fmt(a.anomaly_score)}</div>
              <ScoreBar score={a.anomaly_score} cfg={cfg} />
              <div className="text-[11px] text-slate-500">
                Largest per-sensor deviation (RMS of z-scores) from this machine's {a.operating_state} baseline.
              </div>
            </div>

            <div className="card">
              <div className="label">Persistence</div>
              <div className="text-3xl font-semibold text-white mt-2 tabular-nums">{a.persistence}</div>
              <div className="flex gap-1.5 mt-3">
                {Array.from({ length: pWin || 5 }).map((_, i) => (
                  <div key={i} className={`h-3 flex-1 rounded ${i < pNow ? "bg-amber-400" : "bg-slate-800"}`} />
                ))}
              </div>
              <div className="text-[11px] text-slate-500 mt-2">
                Flagged windows out of the last {pWin}. {cfg ? `A warning needs ${cfg.persistence.min_flagged}.` : ""}
              </div>
            </div>
          </div>

          {learning && base.data && (
            <div className="card mb-4">
              <div className="label mb-3">Learning this machine's normal behaviour</div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {base.data.states.map((s) => (
                  <div key={s.operating_state}>
                    <div className="flex justify-between text-sm">
                      <span className="text-slate-300">{s.operating_state}</span>
                      <span className="text-slate-400 tabular-nums">{s.samples}/{s.needed}</span>
                    </div>
                    <div className="h-2 rounded bg-slate-800 mt-1">
                      <div className="h-2 rounded bg-sky-400" style={{ width: `${Math.min(100, (100 * s.samples) / s.needed)}%` }} />
                    </div>
                    <div className="text-[11px] text-slate-500 mt-1">{s.status === "READY" ? "Ready" : "Learning"}</div>
                  </div>
                ))}
              </div>
              <p className="text-xs text-slate-500 mt-3">
                Run the machine normally. Scoring starts once the current state's baseline is ready (one window every 2 s).
              </p>
            </div>
          )}

          <div className="card">
            <div className="label mb-3">Sensors</div>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              {(spec?.modalities || ["vibration", "acoustic", "temperature", "current"]).map((m) => {
                const q = conn.data?.sensor_quality?.[m]
                const score = a.modality_scores?.[m]
                const agrees = (a.agreeing_modalities || []).includes(m)
                return (
                  <div key={m} className="rounded-lg border border-edge p-3">
                    <div className="flex items-center justify-between">
                      <span className="text-slate-200 capitalize">{m}</span>
                      <StatusPill tone={QUALITY_TONE[q] || "muted"}>{q || "—"}</StatusPill>
                    </div>
                    <div className="text-[11px] text-slate-500">{spec?.sensors?.[m]}</div>
                    <div className="flex items-baseline justify-between mt-2">
                      <span className="text-xs text-slate-400">Deviation score</span>
                      <span className={`tabular-nums ${agrees ? "text-amber-300 font-semibold" : "text-white"}`}>{fmt(score)}</span>
                    </div>
                    {agrees && <div className="text-[11px] text-amber-300 mt-1">This sensor sees a deviation</div>}
                  </div>
                )
              })}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
