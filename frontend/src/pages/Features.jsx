import { useParams } from "react-router-dom"
import { usePoll } from "../lib/usePoll.js"
import { fmt, useEngineConfig, useSpec } from "../lib/spec.js"
import { clock } from "../lib/status.js"
import MachineHeader from "../components/MachineHeader.jsx"

// Features tab: the latest 17-feature vector (Paper 1, Table III) next to this
// machine's normal value for the current state, and how far it is from normal (z).
export default function Features() {
  const { id } = useParams()
  const spec = useSpec()
  const cfg = useEngineConfig()
  const vec = usePoll(`/api/telemetry/machine/${id}/latest`, 2000)
  const latest = usePoll(`/api/health/machine/${id}/latest`, 2000)
  const base = usePoll(`/api/health/machine/${id}/baseline`, 10000)
  const state = latest.data?.operating_state
  const means = base.data?.states.find((s) => s.operating_state === state)?.means || {}
  const z = latest.data?.z_scores || {}
  const flag = cfg?.thresholds.sensor_agrees ?? 3
  const missing = new Set([...(vec.data?.missing_features || []), ...(vec.data?.invalid_features || [])])

  return (
    <div>
      <MachineHeader title="Feature vector" />
      <div className="card overflow-x-auto">
        <div className="flex flex-wrap justify-between gap-2 mb-3">
          <div className="label">Latest window {vec.data && <span className="normal-case text-slate-500">· {clock(vec.data.window_start)}–{clock(vec.data.window_end)} · seq {vec.data.seq}</span>}</div>
          <div className="text-xs text-slate-500">Spec v{spec?.feature_spec_version} · state {state || "—"}</div>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500">
              <th className="py-2 pr-3 font-normal">#</th>
              <th className="py-2 pr-3 font-normal">Feature</th>
              <th className="py-2 pr-3 font-normal">Sensor</th>
              <th className="py-2 pr-3 font-normal">Domain</th>
              <th className="py-2 pr-3 font-normal text-right">Value</th>
              <th className="py-2 pr-3 font-normal text-right">Normal ({state || "—"})</th>
              <th className="py-2 pr-3 font-normal text-right">z</th>
              <th className="py-2 font-normal w-40">Deviation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-edge">
            {(spec?.definitions || []).map((d) => {
              const v = vec.data?.features?.[d.name]
              const zz = z[d.name]
              const bad = missing.has(d.name)
              const w = zz == null ? 0 : Math.min(50, (Math.abs(zz) / (2 * flag)) * 50)
              return (
                <tr key={d.name}>
                  <td className="py-2 pr-3 text-slate-500">{d.index}</td>
                  <td className="py-2 pr-3 text-slate-200">{d.label}</td>
                  <td className="py-2 pr-3 text-slate-400">{spec.sensors[d.modality]}</td>
                  <td className="py-2 pr-3 text-slate-500">{d.domain}</td>
                  <td className={`py-2 pr-3 text-right tabular-nums ${bad ? "text-rose-300" : "text-white"}`}>
                    {bad ? "missing" : fmt(v, 4)} {!bad && d.unit && <span className="text-slate-500">{d.unit}</span>}
                  </td>
                  <td className="py-2 pr-3 text-right tabular-nums text-slate-400">{fmt(means[d.name], 4)}</td>
                  <td className={`py-2 pr-3 text-right tabular-nums ${zz != null && Math.abs(zz) >= flag ? "text-amber-300 font-semibold" : "text-slate-300"}`}>
                    {zz == null ? "—" : zz.toFixed(1)}
                  </td>
                  <td className="py-2">
                    <div className="relative h-2 bg-slate-800 rounded">
                      <div className="absolute top-0 h-2 w-px bg-slate-500" style={{ left: "50%" }} />
                      {zz != null && (
                        <div className={`absolute top-0 h-2 rounded ${Math.abs(zz) >= flag ? "bg-amber-400" : "bg-cyan-500/70"}`}
                          style={zz >= 0 ? { left: "50%", width: `${w}%` } : { right: "50%", width: `${w}%` }} />
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <p className="text-xs text-slate-500 mt-3">
          z = (value − normal mean) / (normal spread). Highlighted at |z| ≥ {flag}. z is shown only once this state's baseline is ready.
        </p>
      </div>
    </div>
  )
}
