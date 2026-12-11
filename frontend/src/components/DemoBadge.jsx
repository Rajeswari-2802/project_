export default function DemoBadge({ show }) {
  if (!show) return null
  return (
    <span className="inline-block ml-2 px-2 py-0.5 text-[10px] font-semibold rounded bg-amber-500/20 text-amber-300 border border-amber-500/40">
      DEMO
    </span>
  )
}