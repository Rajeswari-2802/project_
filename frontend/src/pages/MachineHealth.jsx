import { useEffect, useState } from "react"
import { Link, useParams } from "react-router-dom"
import { safeGet } from "../api/client.js"
import MachineTabs from "../components/MachineTabs.jsx"
import HealthRing from "../components/HealthRing.jsx"
import DemoBadge from "../components/DemoBadge.jsx"
import { ArrowLeft } from "lucide-react"

const DEMO = {
  machine_id: "LOOM-003",
  score: 64,
  operating_state: "HIGH_LOAD",
  condition: "WARNING",
  sensors: {
    vibration: "Elevated",
    acoustic: "Elevated",
    temperature: "Normal",
    current: "Normal",
  },
}

export default function MachineHealth() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [demo, setDemo] = useState(false)

  useEffect(() => {
    ;(async () => {
      const r = await safeGet(`/api/predictions/machine/${id}/summary`, DEMO)
      setData(r.data)
      if (r.demo) setDemo(true)
    })()
  }, [id])

  const d = data || DEMO
  const tone =
    d.condition === "CRITICAL"
      ? "text-rose-400"
      : d.condition === "WARNING"
      ? "text-amber-400"
      : "text-emerald-400"

  return (
    <div>
      <div className="flex items-center gap-3 mb-4">
        <Link to="/machines" className="text-slate-400 hover:text-white">
          <ArrowLeft size={18} />
        </Link>
        <h1 className="text-2xl font-semibold text-white">{id}</h1>
        <span className={`text-sm ${tone}`}>● {d.condition}</span>
        <DemoBadge show={demo} />
      </div>

      <MachineTabs />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
        <div className="card flex flex-col items-center justify-center">
          <div className="label mb-3">Health Score</div>
          <HealthRing score={d.score ?? d.latest_health_score ?? 0} />
        </div>

        <div className="card lg:col-span-2">
          <div className="label">Operating State</div>
          <div className="text-2xl font-semibold text-white mt-1">
            {d.operating_state ?? d.state ?? "STEADY_RUN"}
          </div>

          <div className="label mt-5 mb-2">Sensor Status</div>
          <div className="grid grid-cols-2 gap-3">
            {Object.entries(d.sensors || {}).map(([k, v]) => {
              const bad = String(v).toLowerCase().includes("elev") || String(v).toLowerCase().includes("abnormal")
              return (
                <div key={k} className="flex items-center justify-between text-sm">
                  <span className="text-slate-300 capitalize">{k}</span>
                  <span className={bad ? "text-amber-400" : "text-emerald-400"}>
                    {bad ? "⚠" : "✓"} {v}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="label mb-2">Current Condition</div>
        <div className="text-slate-200">
          Possible mechanical abnormality detected. Inspect bearing, coupling and fastening
          during the next maintenance opportunity.
        </div>
        <div className="flex gap-3 mt-5">
          <Link to={`/machines/${id}/ai`} className="btn-primary">View AI Analysis</Link>
          <Link to={`/machines/${id}/maintenance`} className="btn-ghost">View Maintenance</Link>
        </div>
      </div>
    </div>
  )
}