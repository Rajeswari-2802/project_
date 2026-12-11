export default function StatCard({ label, value, tone = "default", hint }) {
  const toneMap = {
    default: "text-white",
    good: "text-emerald-400",
    warn: "text-amber-400",
    bad: "text-rose-400",
  }
  return (
    <div className="card">
      <div className="label">{label}</div>
      <div className={`value mt-2 ${toneMap[tone]}`}>{value}</div>
      {hint && <div className="text-xs text-slate-500 mt-1">{hint}</div>}
    </div>
  )
}