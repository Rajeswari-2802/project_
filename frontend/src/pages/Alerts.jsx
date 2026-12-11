import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { safeGet } from "../api/client.js"
import DemoBadge from "../components/DemoBadge.jsx"

const DEMO = [
  { alert_id: 1, machine_id: "LOOM-003", title: "Vibration abnormal", severity: "HIGH", timestamp: "2026-09-15T10:42:00Z", status: "NEW" },
  { alert_id: 2, machine_id: "LOOM-004", title: "Condition critical", severity: "CRITICAL", timestamp: "2026-09-15T10:31:00Z", status: "NEW" },
  { alert_id: 3, machine_id: "LOOM-008", title: "Temperature elevated", severity: "MEDIUM", timestamp: "2026-09-15T09:20:00Z", status: "RESOLVED" },
]

export default function Alerts() {
  const [rows, setRows] = useState([])
  const [demo, setDemo] = useState(false)

  useEffect(() => {
    ;(async () => {
      const r = await safeGet("/api/alerts", DEMO)
      setRows(r.data || [])
      if (r.demo) setDemo(true)
    })()
  }, [])

  const sevColor = (s) =>
    s === "CRITICAL"
      ? "text-rose-400"
      : s === "HIGH"
      ? "text-amber-400"
      : s === "MEDIUM"
      ? "text-yellow-300"
      : "text-slate-400"

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        Alerts <DemoBadge show={demo} />
      </h1>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-slate-400 border-b border-edge">
              <th className="py-2 pr-4">Machine</th>
              <th className="py-2 pr-4">Alert</th>
              <th className="py-2 pr-4">Severity</th>
              <th className="py-2 pr-4">Time</th>
              <th className="py-2 pr-4">Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.alert_id} className="border-b border-edge/50 hover:bg-slate-800/40">
                <td className="py-3 pr-4">
                  <Link to={`/machines/${a.machine_id}`} className="text-cyan-300 hover:underline">
                    {a.machine_id}
                  </Link>
                </td>
                <td className="py-3 pr-4 text-slate-200">{a.title}</td>
                <td className={`py-3 pr-4 ${sevColor(a.severity)}`}>{a.severity}</td>
                <td className="py-3 pr-4 text-slate-400">
                  {a.timestamp ? new Date(a.timestamp).toLocaleString() : "—"}
                </td>
                <td className="py-3 pr-4 text-slate-300">{a.status || "NEW"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}