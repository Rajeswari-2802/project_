import { useParams } from "react-router-dom"
import MachineTabs from "../components/MachineTabs.jsx"
import DemoBadge from "../components/DemoBadge.jsx"

export default function Maintenance() {
  const { id } = useParams()
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-4">
        {id} — Maintenance <DemoBadge show />
      </h1>
      <MachineTabs />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="card">
          <div className="label">Priority</div>
          <div className="text-3xl font-bold text-amber-400 mt-2">HIGH</div>
        </div>
        <div className="card lg:col-span-2">
          <div className="label">Observed Condition</div>
          <div className="text-slate-200 mt-2">
            Possible bearing-related mechanical abnormality detected.
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-4">
        <div className="card">
          <div className="label mb-3">Evidence</div>
          <ul className="space-y-2 text-sm text-slate-300">
            <li>✓ Increased vibration deviation</li>
            <li>✓ Increased acoustic energy</li>
            <li>✓ Elevated bearing-model probability</li>
            <li>✓ Current within baseline</li>
          </ul>
        </div>

        <div className="card">
          <div className="label mb-3">Recommended Inspection</div>
          <ol className="space-y-2 text-sm text-slate-300 list-decimal list-inside">
            <li>Inspect bearing condition</li>
            <li>Check coupling and alignment</li>
            <li>Check mechanical fastening</li>
            <li>Compare with previous trend</li>
          </ol>
        </div>
      </div>

      <div className="card mt-4 flex items-center justify-between">
        <div className="text-sm text-slate-400">Status: <span className="text-amber-400">OPEN</span></div>
        <div className="flex gap-3">
          <button className="btn-ghost">Mark Acknowledged</button>
          <button className="btn-primary">Mark Inspected</button>
        </div>
      </div>
    </div>
  )
}