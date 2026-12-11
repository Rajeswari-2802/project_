import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { safeGet } from "../api/client.js"
import DemoBadge from "../components/DemoBadge.jsx"

const DEMO = [
  { machine_id: "LOOM-001", machine_type: "Power Loom", manufacturer: "XYZ", model: "ABC-100", rated_rpm: 1200, motor_rating_kw: 5, active: true },
  { machine_id: "LOOM-002", machine_type: "Power Loom", manufacturer: "XYZ", model: "ABC-100", rated_rpm: 1200, motor_rating_kw: 5, active: true },
  { machine_id: "LOOM-003", machine_type: "Power Loom", manufacturer: "XYZ", model: "ABC-100", rated_rpm: 1200, motor_rating_kw: 5, active: true },
  { machine_id: "LOOM-004", machine_type: "Power Loom", manufacturer: "XYZ", model: "ABC-100", rated_rpm: 1200, motor_rating_kw: 5, active: true },
]

const HEALTH = {
  "LOOM-001": { score: 92, condition: "HEALTHY", state: "STEADY_RUN" },
  "LOOM-002": { score: 87, condition: "HEALTHY", state: "STEADY_RUN" },
  "LOOM-003": { score: 64, condition: "WARNING", state: "HIGH_LOAD" },
  "LOOM-004": { score: 38, condition: "CRITICAL", state: "STEADY_RUN" },
}

export default function Machines() {
  const [machines, setMachines] = useState([])
  const [demo, setDemo] = useState(false)
  const [q, setQ] = useState("")

  useEffect(() => {
    ;(async () => {
      const r = await safeGet("/api/machines", DEMO)
      setMachines(r.data || [])
      if (r.demo) setDemo(true)
    })()
  }, [])

  const filtered = machines.filter((m) =>
    m.machine_id.toLowerCase().includes(q.toLowerCase())
  )

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        Machines <DemoBadge show={demo} />
      </h1>

      <input
        placeholder="Search machines..."
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="w-full max-w-md mb-6 px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
      />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((m) => {
          const h = HEALTH[m.machine_id] || { score: 100, condition: "HEALTHY", state: "STEADY_RUN" }
          const tone =
            h.condition === "CRITICAL"
              ? "text-rose-400"
              : h.condition === "WARNING"
              ? "text-amber-400"
              : "text-emerald-400"
          return (
            <div key={m.machine_id} className="card">
              <div className="flex items-center justify-between mb-2">
                <div className="text-lg font-semibold text-white">{m.machine_id}</div>
                <span className={`text-xs ${tone}`}>● {h.condition}</span>
              </div>
              <div className="text-sm text-slate-400 mb-3">{m.machine_type}</div>
              <div className="flex items-end justify-between">
                <div>
                  <div className="label">Operating State</div>
                  <div className="text-sm text-slate-200">{h.state}</div>
                </div>
                <div className="text-right">
                  <div className="label">Health</div>
                  <div className={`text-2xl font-bold ${tone}`}>{h.score}</div>
                </div>
              </div>
              <Link
                to={`/machines/${m.machine_id}`}
                className="btn-ghost w-full mt-4 text-center block"
              >
                View
              </Link>
            </div>
          )
        })}
      </div>
    </div>
  )
}