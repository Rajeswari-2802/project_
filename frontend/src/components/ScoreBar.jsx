// Horizontal anomaly-score scale with the engine's own thresholds marked.
export default function ScoreBar({ score, cfg, max = 10 }) {
  const t = cfg?.thresholds
  const pct = (v) => `${Math.min(100, Math.max(0, (v / max) * 100))}%`
  const has = score !== null && score !== undefined
  const color = !has || !t ? "bg-slate-500" : score >= t.critical ? "bg-rose-500" : score >= t.abnormal ? "bg-orange-400" : score >= t.warning ? "bg-amber-400" : "bg-emerald-400"
  return (
    <div className="mt-3">
      <div className="relative h-2 rounded-full bg-slate-800">
        {has && <div className={`absolute left-0 top-0 h-2 rounded-full ${color}`} style={{ width: pct(score) }} />}
        {t && [t.warning, t.abnormal, t.critical].map((v) => (
          <div key={v} className="absolute -top-1 h-4 w-px bg-slate-400" style={{ left: pct(v) }} />
        ))}
      </div>
      {t && (
        <div className="relative h-4 text-[10px] text-slate-500 mt-1">
          <span className="absolute -translate-x-1/2" style={{ left: pct(t.warning) }}>{t.warning}</span>
          <span className="absolute -translate-x-1/2" style={{ left: pct(t.abnormal) }}>{t.abnormal}</span>
          <span className="absolute -translate-x-1/2" style={{ left: pct(t.critical) }}>{t.critical}</span>
        </div>
      )}
    </div>
  )
}
