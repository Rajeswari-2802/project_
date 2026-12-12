import { TONE_DOT, TONE_PILL } from "../lib/status.js"

export default function StatusPill({ tone = "muted", children, title }) {
  return (
    <span title={title} className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md border text-xs font-medium ${TONE_PILL[tone]}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${TONE_DOT[tone]}`} />
      {children}
    </span>
  )
}
