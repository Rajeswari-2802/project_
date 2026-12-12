import { LogOut } from "lucide-react"
import { useAuth } from "../context/AuthContext.jsx"

const ROLE_LABELS = {
  SUPER_ADMIN: "Platform Admin",
  COMPANY_ADMIN: "Company Admin",
  TECHNICIAN: "Technician",
  OPERATOR: "Operator",
}

export default function Topbar() {
  const { user, logout } = useAuth()
  const company = user?.company_name || (user?.role === "SUPER_ADMIN" ? "All companies" : "")

  return (
    <header className="h-14 border-b border-edge bg-panel flex items-center justify-between px-5">
      <div className="text-sm text-slate-400">{company} · Factory Overview</div>
      <div className="flex items-center gap-4">
        <div className="text-right leading-tight">
          <div className="text-sm text-slate-200">{user?.name}</div>
          <div className="text-[11px] text-slate-500">{ROLE_LABELS[user?.role] || user?.role}</div>
        </div>
        <button onClick={logout} className="text-slate-400 hover:text-white" title="Logout">
          <LogOut size={16} />
        </button>
      </div>
    </header>
  )
}
