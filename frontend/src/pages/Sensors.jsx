import { useEffect, useState } from "react"
import { safeGet } from "../api/client.js"
import DemoBadge from "../components/DemoBadge.jsx"

const DEMO_MACHINES = ["LOOM-001", "LOOM-002", "LOOM-003", "LOOM-004"]

const DEMO_SENSORS = {
  "LOOM-003": [
    { sensor_id: "S001", sensor_type: "vibration", location: "Bearing", sampling_rate_hz: 1000, calibration_status: "CALIBRATED", active: true },
    { sensor_id: "S002", sensor_type: "acoustic", location: "Motor", sampling_rate_hz: 16000, calibration_status: "CALIBRATED", active: true },
    { sensor_id: "S003", sensor_type: "temperature", location: "Bearing", sampling_rate_hz: 1, calibration_status: "CALIBRATED", active: true },
    { sensor_id: "S004", sensor_type: "current", location: "Motor", sampling_rate_hz: 1000, calibration_status: "CALIBRATED", active: true },
  ],
}

export default function Sensors() {
  const [machineId, setMachineId] = useState("LOOM-003")
  const [sensors, setSensors] = useState([])
  const [demo, setDemo] = useState(false)

  useEffect(() => {
    ;(async () => {
      const r = await safeGet(`/api/sensors?machine_id=${machineId}`, DEMO_SENSORS[machineId] || [])
      setSensors(r.data || [])
      if (r.demo) setDemo(true)
    })()
  }, [machineId])

  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        Sensors <DemoBadge show={demo} />
      </h1>

      <div className="mb-5">
        <label className="label block mb-2">Select Machine</label>
        <select
          value={machineId}
          onChange={(e) => setMachineId(e.target.value)}
          className="px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
        >
          {DEMO_MACHINES.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-slate-400 border-b border-edge">
              <th className="py-2 pr-4">Sensor</th>
              <th className="py-2 pr-4">Type</th>
              <th className="py-2 pr-4">Location</th>
              <th className="py-2 pr-4">Sampling</th>
              <th className="py-2 pr-4">Calibration</th>
              <th className="py-2 pr-4">Status</th>
            </tr>
          </thead>
          <tbody>
            {sensors.map((s) => (
              <tr key={s.sensor_id} className="border-b border-edge/50">
                <td className="py-3 pr-4 text-white">{s.sensor_id}</td>
                <td className="py-3 pr-4 text-slate-200 capitalize">{s.sensor_type}</td>
                <td className="py-3 pr-4 text-slate-300">{s.location}</td>
                <td className="py-3 pr-4 text-slate-300">
                  {s.sampling_rate_hz ? `${s.sampling_rate_hz} Hz` : "—"}
                </td>
                <td className="py-3 pr-4 text-slate-300">{s.calibration_status}</td>
                <td className="py-3 pr-4">
                  <span className={s.active ? "text-emerald-400" : "text-slate-500"}>
                    {s.active ? "● Connected" : "○ Inactive"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}