// Prototype health indicator H = 100·clip(1 − (A−1)/7) from the engine.
// It is NOT remaining useful life; the label below the ring says so.
export default function HealthRing({ score, size = 140 }) {
  const has = score !== null && score !== undefined
  const s = has ? Math.round(score) : 0
  const radius = size / 2 - 10
  const circ = 2 * Math.PI * radius
  const offset = circ - (s / 100) * circ
  const color = !has ? "#334155" : s >= 80 ? "#34d399" : s >= 50 ? "#fbbf24" : "#f43f5e"
  return (
    <svg width={size} height={size} role="img" aria-label={has ? `Health indicator ${s}` : "No health indicator yet"}>
      <circle cx={size / 2} cy={size / 2} r={radius} stroke="#1e293b" strokeWidth="10" fill="none" />
      {has && (
        <circle cx={size / 2} cy={size / 2} r={radius} stroke={color} strokeWidth="10" fill="none"
          strokeDasharray={circ} strokeDashoffset={offset} strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      )}
      <text x="50%" y="50%" textAnchor="middle" dy="0.35em" fill={has ? "white" : "#64748b"} fontSize={has ? 28 : 16} fontWeight="600">
        {has ? s : "—"}
      </text>
    </svg>
  )
}
