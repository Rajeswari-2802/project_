import { useEffect, useMemo, useState } from "react"
import { useParams } from "react-router-dom"
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts"
import MachineTabs from "../components/MachineTabs.jsx"
import DemoBadge from "../components/DemoBadge.jsx"
import { safeGet } from "../api/client.js"

function generateSeries(base, amp, n = 60) {
  return Array.from({ length: n }, (_, i) => ({
    t: i,
    v: base + Math.sin(i / 3) * amp + (Math.random() - 0.5) * amp * 0.4,
  }))
}

export default function LiveSignals() {
  const { id } = useParams()
  const [demo, setDemo] = useState(false)
  const [vib, setVib] = useState([])
  const [acu, setAcu] = useState([])
  const [tmp, setTmp] = useState([])
  const [cur, setCur] = useState([])

  useEffect(() => {
    ;(async () => {
      const r = await safeGet(`/api/data/machine/${id}?limit=200`, null)
      if (!r.data || !Array.isArray(r.data) || r.data.length === 0) {
        setDemo(true)
        setVib(generateSeries(1.8, 0.4))
        setAcu(generateSeries(0.32, 0.08))
        setTmp(generateSeries(48, 0.6))
        setCur(generateSeries(4.3, 0.2))
        return
      }
      // If real data exists, map it (best-effort — falls back if shape differs)
      const v = r.data.map((r, i) => ({ t: i, v: r.values?.x ?? r.values?.vibration_rms ?? 0 }))
      const a = r.data.map((r, i) => ({ t: i, v: r.values?.value ?? 0 }))
      const tt = r.data.map((r, i) => ({ t: i, v: r.values?.temperature ?? r.values?.value ?? 0 }))
      const c = r.data.map((r, i) => ({ t: i, v: r.values?.current ?? r.values?.value ?? 0 }))
      setVib(v); setAcu(a); setTmp(tt); setCur(c)
    })()
  }, [id])

  const charts = useMemo(
    () => [
      { key: "vibration", title: "Vibration", data: vib, color: "#22d3ee" },
      { key: "acoustic", title: "Acoustic", data: acu, color: "#a78bfa" },
      { key: "temperature", title: "Temperature", data: tmp, color: "#f59e0b" },
      { key: "current", title: "Current", data: cur, color: "#34d399" },
    ],
    [vib, acu, tmp, cur]
  )

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        {id} — Live Signals <DemoBadge show={demo} />
      </h1>
      <MachineTabs />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {charts.map((c) => (
          <div key={c.key} className="card">
            <div className="flex items-center justify-between mb-3">
              <div className="label">{c.title}</div>
              <span className="text-[10px] text-emerald-400">● LIVE</span>
            </div>
            <div style={{ width: "100%", height: 180 }}>
              <ResponsiveContainer>
                <LineChart data={c.data}>
                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                  <XAxis dataKey="t" stroke="#475569" tick={{ fontSize: 10 }} />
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