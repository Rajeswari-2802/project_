import { useEffect, useState } from "react"
import client from "../api/client.js"

// The 17-feature spec (labels, units, sensors) comes from the backend's
// feature_spec.py via GET /api/telemetry/spec, so nothing is hardcoded here.
let cache = null

export function useSpec() {
  const [spec, setSpec] = useState(cache)
  useEffect(() => {
    if (cache) return
    client.get("/api/telemetry/spec").then((res) => {
      const byName = Object.fromEntries(res.data.definitions.map((d) => [d.name, d]))
      const modalities = []
      for (const d of res.data.definitions) if (!modalities.includes(d.modality)) modalities.push(d.modality)
      cache = { ...res.data, byName, modalities }
      setSpec(cache)
    }).catch(() => {})
  }, [])
  return spec
}

export function fmt(value, digits = 3) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—"
  const n = Number(value)
  if (Math.abs(n) >= 1000) return n.toFixed(0)
  return Number(n.toPrecision(digits)).toString()
}

// Engine thresholds from GET /api/health/config (services/health/config.py).
let cfgCache = null
export function useEngineConfig() {
  const [cfg, setCfg] = useState(cfgCache)
  useEffect(() => {
    if (cfgCache) return
    client.get("/api/health/config").then((res) => { cfgCache = res.data; setCfg(cfgCache) }).catch(() => {})
  }, [])
  return cfg
}
