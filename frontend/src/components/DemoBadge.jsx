// Shows where the numbers come from. DEMO = simulator (synthetic), REAL = ESP32 hardware.
// Synthetic numbers prove the software works; they are never experimental results.
export default function DemoBadge({ mode, show }) {
  const m = mode || (show ? "DEMO" : null)
  if (!m) return null
  const real = m === "REAL"
  return (
    <span
      title={real ? "Measured by the ESP32-S3 sensors" : "Synthetic data from the device simulator, not measurements"}
      className={`inline-block align-middle ml-2 px-2 py-0.5 text-[10px] font-semibold rounded border ${
        real ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40" : "bg-amber-500/20 text-amber-300 border-amber-500/40"
      }`}
    >
      {real ? "REAL DATA" : "DEMO DATA"}
    </span>
  )
}
