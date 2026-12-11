import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { safeGet } from "../api/client.js"
import StatCard from "../components/StatCard.jsx"
import DemoBadge from "../components/DemoBadge.jsx"
import { AlertTriangle } from "lucide-react"

const DEMO_MACHINES = [
  { machine_id: "LOOM-001", machine_type: "Power Loom", active: true },
  { machine_id: "LOOM-002", machine_type: "Power Loom", active: true },
  { machine_id: "LOOM-003", machine_type: "Power Loom", active: true },
  { machine_id: "LOOM-004", machine_type: "Power Loom", active: true },
]

const DEMO_HEALTH = {
  "LOOM-001": { score: 92, state: "STEADY_RUN", condition: "HEALTHY" },
  "LOOM-002": { score: 87, state: "STEADY_RUN", condition: "HEALTHY" },
  "LOOM-003": { score: 64, state: "HIGH_LOAD", condition: "WARNING" },
  "LOOM-004": { score: 38, state: "STEADY_RUN", condition: "CRITICAL" },
}

export default function Overview() {
  const [machines, setMachines] = useState([])
  const [alerts, setAlerts] = useState([])
  const [demo, setDemo] = useState(false)

  useEffect(() => {
    ;(async () => {
      const m = await safeGet("/api/machines", DEMO_MACHINES)
      setMachines(m.data || [])
      if (m.demo) setDemo(true)

      const a = await safeGet("/api/alerts?active_only=true", [
        { alert_id: 1, machine_id: "LOOM-003", title: "Abnormal vibration", severity: "HIGH" },
        { alert_id: 2, machine_id: "LOOM-004", title: "Condition requires inspection", severity: "CRITICAL" },
      ])
      setAlerts(a.data || [])
    })()
  }, [])

  const healthy = machines.filter((m) => (DEMO_HEALTH[m.machine_id]?.score ?? 100) >= 80).length
  const attention = machines.length - healthy

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold text-white">
          Factory Overview <DemoBadge show={demo} />
        </h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <StatCard label="Total Machines" value={machines.length} />
        <StatCard label="Healthy" value={healthy} tone="good" />
        <StatCard label="Attention" value={attention} tone="warn" />
      </div>

      <div className="card mb-6">
        <div className="label mb-4">Machine Status</div>
        <div className="divide-y divide-edge">
          {machines.map((m) => {
            const h = DEMO_HEALTH[m.machine_id] || { score: 100, condition: "HEALTHY" }
            const tone =
              h.condition === "CRITICAL"
                ? "text-rose-400"
                : h.condition === "WARNING"
                ? "text-amber-400"
                : "text-emerald-400"
            return (
              <Link
                key={m.machine_id}
                to={`/machines/${m.machine_id}`}
                className="flex items-center justify-between py-3 hover:bg-slate-800/40 px-2 rounded"
              >
                <div className="flex items-center gap-3">
                  <span className={`text-lg ${tone}`}>●</span>
                  <span className="font-medium text-white">{m.machine_id}</span>
                  <span className="text-slate-400 text-sm">{m.machine_type}</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className={`text-sm ${tone}`}>{h.condition}</span>
                  <span className="text-white font-semibold">{h.score}</span>
                </div>
              </Link>
            )
          })}
        </div>
      </div>

      <div className="card">
        <div className="label mb-4 flex items-center gap-2">
          <AlertTriangle size={14} /> Recent Alerts
        </div>
        {alerts.length === 0 ? (
          <div className="text-slate-500 text-sm">No active alerts.</div>
        ) : (
          <ul className="space-y-2">
            {alerts.map((a) => (
              <li key={a.alert_id} className="flex items-center justify-between text-sm">
                <span className="text-slate-300">
                  <span className="text-amber-400 mr-2">⚠</span>
                  {a.machine_id} — {a.title}
                </span>
                <span className="text-xs text-slate-500">{a.severity}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}