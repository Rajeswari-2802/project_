import { useParams } from "react-router-dom"
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts"
import MachineTabs from "../components/MachineTabs.jsx"
import DemoBadge from "../components/DemoBadge.jsx"

function series(base, amp, n = 30) {
  return Array.from({ length: n }, (_, i) => ({
    d: `Day ${i + 1}`,
    v: base + Math.sin(i / 4) * amp + (Math.random() - 0.5) * amp,
  }))
}

const CHARTS = [
  { title: "Health Score — Last 30 Days", data: series(85, -10), color: "#34d399" },
  { title: "Vibration Trend", data: series(1.8, 0.4), color: "#22d3ee" },
  { title: "Temperature Trend", data: series(48, 0.8), color: "#f59e0b" },
  { title: "Current Trend", data: series(4.3, 0.2), color: "#a78bfa" },
]

export default function History() {
  const { id } = useParams()
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        {id} — Historical Trends <DemoBadge show />
      </h1>
      <MachineTabs />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {CHARTS.map((c) => (
          <div key={c.title} className="card">
            <div className="label mb-3">{c.title}</div>
            <div style={{ width: "100%", height: 200 }}>
              <ResponsiveContainer>
                <LineChart data={c.data}>
                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                  <XAxis dataKey="d" stroke="#475569" tick={{ fontSize: 10 }} />
                  <YAxis stroke="#475569" tick={{ fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b" }} />
                  <Line type="monotone" dataKey="v" stroke={c.color} strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}