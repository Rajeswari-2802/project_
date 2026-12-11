import { useParams } from "react-router-dom"
import MachineTabs from "../components/MachineTabs.jsx"
import DemoBadge from "../components/DemoBadge.jsx"

const MODELS = [
  { name: "Bearing", value: 82 },
  { name: "Misalignment", value: 21 },
  { name: "Shaft", value: 13 },
  { name: "Loosening", value: 68 },
  { name: "Electrical / Current", value: 8 },
]

export default function AIAnalysis() {
  const { id } = useParams()

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        {id} — AI Analysis <DemoBadge show />
      </h1>
      <MachineTabs />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="card">
          <div className="label">Anomaly Detection</div>
          <div className="text-2xl font-semibold text-amber-400 mt-2">ABNORMAL</div>
          <div className="text-sm text-slate-400 mt-1">Confidence: 82%</div>
          <div className="text-xs text-slate-500 mt-3">
            Two-stage design: unsupervised anomaly first, then optional fault classification.
          </div>
        </div>

        <div className="card lg:col-span-2">
          <div className="label mb-4">Fault Model Evidence</div>
          <div className="space-y-3">
            {MODELS.map((m) => (
              <div key={m.name}>
                <div className="flex items-center justify-between text-sm mb-1">
                  <span className="text-slate-300">{m.name}</span>
                  <span className="text-white">{m.value}%</span>
                </div>
                <div className="h-2 bg-slate-800 rounded overflow-hidden">
                  <div
                    className="h-full bg-cyan-400"
                    style={{ width: `${m.value}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card mt-4">
        <div className="label mb-3">Why was this flagged?</div>
        <ul className="space-y-1 text-sm text-slate-300 list-disc list-inside">
          <li>Vibration RMS deviation above machine baseline</li>
          <li>Crest factor increase indicates impulsive events</li>
          <li>Acoustic energy elevated</li>
          <li>Temperature remains within normal range</li>
          <li>Current remains within baseline</li>
        </ul>
      </div>
    </div>
  )
}