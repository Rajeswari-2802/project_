import axios from "axios"

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 8000,
})

// Attach demo badge detection — if network fails, caller falls back
export async function safeGet(path, fallback = null) {
  try {
    const res = await client.get(path)
    return { data: res.data, demo: false }
  } catch (err) {
    return { data: fallback, demo: true, error: err.message }
  }
}

export async function safePost(path, body, fallback = null) {
  try {
    const res = await client.post(path, body)
    return { data: res.data, demo: false }
  } catch (err) {
    return { data: fallback, demo: true, error: err.message }
  }
}

export default client