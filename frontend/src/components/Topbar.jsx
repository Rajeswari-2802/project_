import { LogOut } from "lucide-react"
import { useAuth } from "../context/AuthContext.jsx"

export default function Topbar() {
  const { user, logout } = useAuth()
  return (
    <header className="h-14 border-b border-edge bg-panel flex items-center justify-between px-5">
      <div className="text-sm text-slate-400">ABC Textiles · Factory Overview</div>
      <div className="flex items-center gap-4">
        <span className="text-sm text-slate-300">{user?.email}</span>
        <button onClick={logout} className="text-slate-400 hover:text-white" title="Logout">
          <LogOut size={16} />
        </button>
      </div>
    </header>
  )
}