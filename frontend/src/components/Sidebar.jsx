import { NavLink } from "react-router-dom"
import { LayoutDashboard, Factory, AlertTriangle, Radio, History as HistoryIcon } from "lucide-react"

const items = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/machines", label: "Machines", icon: Factory },
  { to: "/alerts", label: "Alerts", icon: AlertTriangle },
  { to: "/sensors", label: "Sensors", icon: Radio },
  { to: "/machines/LOOM-001/history", label: "History", icon: HistoryIcon },
]

export default function Sidebar() {
  return (
    <aside className="w-60 shrink-0 bg-panel border-r border-edge min-h-screen px-3 py-4">
      <div className="px-3 py-3 mb-4">
        <div className="text-lg font-bold text-white tracking-tight">SUMA-TEX</div>
        <div className="text-[11px] text-slate-400">Machine Condition Intelligence</div>
      </div>
      <nav className="flex flex-col gap-1">
        {items.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition ${
                isActive
                  ? "bg-cyan-500/10 text-cyan-300 border border-cyan-500/30"
                  : "text-slate-300 hover:bg-slate-800"
              }`
            }
          >
            <Icon size={16} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}