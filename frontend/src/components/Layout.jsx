import { Outlet } from "react-router-dom"
import Sidebar from "./Sidebar.jsx"
import Topbar from "./Topbar.jsx"

export default function Layout() {
  return (
    <div className="flex min-h-screen bg-ink">
      <Sidebar />
      <div className="flex-1 flex flex-col">
        <Topbar />
        <main className="p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}