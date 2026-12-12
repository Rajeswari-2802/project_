import RecordingPanel from "../components/RecordingPanel.jsx"

export default function Recordings() {
  return (
    <div>
      <h1 className="text-2xl font-semibold text-white mb-1">Recordings</h1>
      <p className="text-sm text-slate-400 mb-4">
        Labelled sessions for the real-data evaluation (docs/evaluation.md). Start one from a machine's Maintenance tab.
        Only windows marked REAL count as experimental data.
      </p>
      <div className="card"><RecordingPanel /></div>
    </div>
  )
}
