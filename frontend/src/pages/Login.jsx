import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext.jsx"

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState("engineer@sumatex.local")
  const [password, setPassword] = useState("demo")

  const onSubmit = (e) => {
    e.preventDefault()
    login(email, "engineer")
    navigate("/", { replace: true })
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-ink">
      <form onSubmit={onSubmit} className="w-full max-w-sm card">
        <div className="text-center mb-6">
          <div className="text-2xl font-bold text-white tracking-tight">SUMA-TEX</div>
          <div className="text-xs text-slate-400 mt-1">Smart Machine Maintenance</div>
        </div>
        <label className="block text-sm text-slate-300 mb-1">Email</label>
        <input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full mb-4 px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
        />
        <label className="block text-sm text-slate-300 mb-1">Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full mb-5 px-3 py-2 rounded-lg bg-slate-900 border border-edge text-slate-100 outline-none focus:border-cyan-400"
        />
        <button type="submit" className="btn-primary w-full">LOGIN</button>
        <div className="text-[11px] text-slate-500 mt-3 text-center">
          Demo credentials — any password works
        </div>
      </form>
    </div>
  )
}