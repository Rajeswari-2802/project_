import axios from "axios"

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

export const SESSION_KEY = "sumatex_session"

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 8000,
})

// ---- Attach the login token to every request ----
client.interceptors.request.use((config) => {
  try {
    const session = JSON.parse(localStorage.getItem(SESSION_KEY) || "null")
    if (session?.token) {
      config.headers.Authorization = `Bearer ${session.token}`
    }
  } catch {
    // corrupted storage: continue without a token; the backend will answer 401
  }
  return config
})

// ---- If the token is missing, expired or invalid, go back to the login page ----
client.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginCall = error.config?.url?.includes("/api/auth/login")
    if (error.response?.status === 401 && !isLoginCall) {
      localStorage.removeItem(SESSION_KEY)
      if (window.location.pathname !== "/login") {
        window.location.assign("/login")
      }
    }
    return Promise.reject(error)
  }
)

// Pages use these helpers. If the backend cannot be reached, `demo: true`
// tells the page to show its DEMO fallback instead of crashing.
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
