import { createContext, useContext, useState } from "react"

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("sumatex_user")
    return raw ? JSON.parse(raw) : null
  })

  const login = (email, role = "engineer") => {
    const u = { email, role }
    localStorage.setItem("sumatex_user", JSON.stringify(u))
    setUser(u)
  }

  const logout = () => {
    localStorage.removeItem("sumatex_user")
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)