// How each engine status is shown. Names come from the backend engine
// (services/health/engine.py); only colours and plain-language help live here.
export const STATUS = {
  NORMAL:            { tone: "good",  text: "Normal",            help: "Behaving like this machine's own normal for the current operating state." },
  WARNING:           { tone: "warn",  text: "Warning",           help: "A deviation has persisted (3 of the last 5 windows). Keep an eye on it." },
  ABNORMAL:          { tone: "bad",   text: "Abnormal",          help: "Strong or multi-sensor deviation. Plan an inspection." },
  CRITICAL:          { tone: "crit",  text: "Critical",          help: "Large deviation in every recent window, seen by 2+ sensors. Inspect soon." },
  SENSOR_ERROR:      { tone: "muted", text: "Sensor error",      help: "Some sensor data is missing or invalid. This is a monitoring problem, not a machine fault." },
  INSUFFICIENT_DATA: { tone: "info",  text: "Learning baseline", help: "The engine is still learning this machine's normal behaviour." },
  MACHINE_OFF:       { tone: "muted", text: "Machine off",       help: "Motor current is below the OFF threshold." },
}

export const CONNECTION = {
  ONLINE:          { tone: "good",  text: "Online" },
  DATA_DELAYED:    { tone: "warn",  text: "Data delayed" },
  OFFLINE:         { tone: "bad",   text: "Offline" },
  NEVER_CONNECTED: { tone: "muted", text: "Never connected" },
  NO_DEVICE:       { tone: "muted", text: "No device" },
}

export const TONE_TEXT = {
  good: "text-emerald-400", warn: "text-amber-400", bad: "text-orange-400", crit: "text-rose-400",
  info: "text-sky-300", muted: "text-slate-400",
}
export const TONE_DOT = {
  good: "bg-emerald-400", warn: "bg-amber-400", bad: "bg-orange-400", crit: "bg-rose-500",
  info: "bg-sky-400", muted: "bg-slate-500",
}
export const TONE_PILL = {
  good: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  warn: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  bad: "bg-orange-500/10 text-orange-300 border-orange-500/30",
  crit: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  info: "bg-sky-500/10 text-sky-300 border-sky-500/30",
  muted: "bg-slate-500/10 text-slate-300 border-slate-500/30",
}

export const SEVERITY_TONE = { LOW: "info", MEDIUM: "warn", HIGH: "bad", CRITICAL: "crit" }

export function statusInfo(s) {
  return STATUS[s] || { tone: "muted", text: s || "No data", help: "" }
}

export function timeAgo(iso) {
  if (!iso) return "never"
  const t = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").getTime()
  const s = Math.max(0, Math.round((Date.now() - t) / 1000))
  if (s < 60) return `${s}s ago`
  if (s < 3600) return `${Math.round(s / 60)} min ago`
  if (s < 86400) return `${Math.round(s / 3600)} h ago`
  return `${Math.round(s / 86400)} d ago`
}

export function clock(iso) {
  if (!iso) return "—"
  const d = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z")
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
}

export function canDo(user, action) {
  const r = user?.role
  const tech = ["SUPER_ADMIN", "COMPANY_ADMIN", "TECHNICIAN"].includes(r)
  return { resetBaseline: tech, record: tech, resolveAlert: tech, ackAlert: !!r }[action] ?? false
}
