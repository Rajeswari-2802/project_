import { useCallback, useEffect, useRef, useState } from "react"
import client from "../api/client.js"

// Fetches `path` now and then every `intervalMs` while the page is open.
// There is NO fake fallback: if the backend cannot be reached, `error` is set
// and the page must say so. Showing made-up numbers would hide a real problem.
export function usePoll(path, intervalMs = 2000) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const alive = useRef(true)

  const load = useCallback(async () => {
    if (!path) return
    try {
      const res = await client.get(path)
      if (!alive.current) return
      setData(res.data)
      setError(null)
    } catch (err) {
      if (!alive.current) return
      setError(readableError(err))
    } finally {
      if (alive.current) setLoading(false)
    }
  }, [path])

  useEffect(() => {
    alive.current = true
    load()
    const t = intervalMs ? setInterval(load, intervalMs) : null
    return () => {
      alive.current = false
      if (t) clearInterval(t)
    }
  }, [load, intervalMs])

  return { data, error, loading, reload: load }
}

export function readableError(err) {
  if (err?.response) {
    const d = err.response.data?.detail
    return typeof d === "string" ? d : `Request failed (${err.response.status}).`
  }
  return "Cannot reach the SUMA-TEX backend. Is it running on port 8000?"
}
