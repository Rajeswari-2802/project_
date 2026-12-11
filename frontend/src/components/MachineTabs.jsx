import { NavLink, useParams } from "react-router-dom"

const tabs = [
  { slug: "", label: "Health" },
  { slug: "signals", label: "Live Signals" },
  { slug: "features", label: "Features" },
  { slug: "ai", label: "AI Analysis" },
  { slug: "maintenance", label: "Maintenance" },
  { slug: "history", label: "History" },
]

export default function MachineTabs() {
  const { id } = useParams()
  return (
    <div className="flex flex-wrap gap-2 border-b border-edge mb-6">
      {tabs.map((t) => {
        const to = `/machines/${id}${t.slug ? "/" + t.slug : ""}`
        return (
          <NavLink
            key={t.slug}
            to={to}
            end={t.slug === ""}
            className={({ isActive }) =>
              `px-4 py-2 text-sm rounded-t-lg border-b-2 transition ${
                isActive
                  ? "border-cyan-400 text-cyan-300"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`
            }
          >
            {t.label}
          </NavLink>
        )
      })}
    </div>
  )
}