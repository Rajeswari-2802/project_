import { useParams } from "react-router-dom"
import MachineTabs from "../components/MachineTabs.jsx"
import DemoBadge from "../components/DemoBadge.jsx"

const GROUPS = [
  {
    title: "Vibration",
    rows: [
      ["RMS", "1.82"],
      ["Peak", "4.61"],
      ["Crest Factor", "2.53"],
      ["Dominant Frequency", "48.2 Hz"],
      ["Spectral Energy", "0.94"],
    ],
  },
  {
    title: "Acoustic",
    rows: [
      ["RMS", "0.32"],
      ["ZCR", "0.18"],
      ["MFCC-1", "-12.4"],
      ["MFCC-2", "8.1"],
      ["Spectral Energy", "0.41"],
    ],
  },
  {
    title: "Temperature",
    rows: [
      ["Temperature", "48.2 °C"],
      ["Moving Average", "47.9 °C"],
      ["Rate of Change", "+0.04 /min"],
    ],
  },
  {
    title: "Current",
    rows: [
      ["RMS", "4.4 A"],
      ["Peak", "6.1 A"],
      ["Variation", "0.15"],
    ],
  },
]

export default function Features() {
  const { id } = useParams()
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        {id} — Feature Analysis <DemoBadge show />
      </h1>
      <MachineTabs />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {GROUPS.map((g) => (
          <div key={g.title} className="card">
            <div className="label mb-3">{g.title}</div>
            <div className="divide-y divide-edge">
              {g.rows.map(([k, v]) => (
                <div key={k} className="flex items-center justify-between py-2 text-sm">
                  <span className="text-slate-300">{k}</span>
                  <span className="text-white font-medium">{v}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="text-xs text-slate-500 mt-4">
        Values shown are demo values until the ESP32-S3 pipeline is connected.
      </div>
    </div>
  )
}