import { createContext, useContext, useState } from "react"
import client, { SESSION_KEY } from "../api/client.js"

const AuthContext = createContext(null)

function loadSession() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) || "null")
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  // session = { token, user: { id, name, email, role, company_id, company_name } }
  const [session, setSession] = useState(loadSession)

  // Checks the email and password with the backend.
  // Throws an Error with a readable message if login fails.
  const login = async (email, password) => {
    try {
      const res = await client.post("/api/auth/login", { email, password })
      const s = { token: res.data.access_token, user: res.data.user }
      localStorage.setItem(SESSION_KEY, JSON.stringify(s))
      setSession(s)
      return s.user
    } catch (err) {
      if (err.response) {
        throw new Error(err.response.data?.detail || "Login failed.")
      }
      throw new Error("Cannot reach the SUMA-TEX backend. Is it running on port 8000?")
    }
  }

  const logout = () => {
    localStorage.removeItem(SESSION_KEY)
    setSession(null)
  }

  return (
    <AuthContext.Provider value={{ user: session?.user ?? null, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
