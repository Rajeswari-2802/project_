import { useState } from "react"
import { useLocation, useNavigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext.jsx"

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    setError("")
    setBusy(true)
    try {
      await login(email.trim(), password)
      const backTo = location.state?.from?.pathname || "/"
      navigate(backTo, { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-ink">
      <form onSubmit={onSubmit} className="w-full max-w-sm card">
        <div className="text-center mb-6">
          <div className="text-2xl font-bold text-white tracking-tight">SUMA-TEX</div>
          <div className="text-xs text-slate-400 mt-1">Smart Machine Maintenance</div>
        </div>

        <label className="block text-sm text-slate-300 mb-1" htmlFor="email">Email</label>
        <input
          id="email"
          type="email"
          autoComplete="username"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full mb-4 px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
        />

        <label className="block text-sm text-slate-300 mb-1" htmlFor="password">Password</label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full mb-5 px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
        />

        {error && (
          <div className="mb-4 text-sm text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </div>
        )}

        <button type="submit" disabled={busy} className="btn-primary w-full disabled:opacity-60">
          {busy ? "Signing in…" : "LOGIN"}
        </button>
      </form>
    </div>
  )
}
