import { Routes, Route, Navigate, useLocation } from "react-router-dom"
import { useAuth } from "./context/AuthContext.jsx"
import Layout from "./components/Layout.jsx"

import Login from "./pages/Login.jsx"
import Overview from "./pages/Overview.jsx"
import Machines from "./pages/Machines.jsx"
import MachineHealth from "./pages/MachineHealth.jsx"
import LiveSignals from "./pages/LiveSignals.jsx"
import Features from "./pages/Features.jsx"
import AIAnalysis from "./pages/AIAnalysis.jsx"
import Maintenance from "./pages/Maintenance.jsx"
import History from "./pages/History.jsx"
import Alerts from "./pages/Alerts.jsx"
import Sensors from "./pages/Sensors.jsx"
import Recordings from "./pages/Recordings.jsx"

function RequireAuth({ children }) {
  const { user } = useAuth()
  const location = useLocation()
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Overview />} />
        <Route path="machines" element={<Machines />} />
        <Route path="machines/:id" element={<MachineHealth />} />
        <Route path="machines/:id/signals" element={<LiveSignals />} />
        <Route path="machines/:id/features" element={<Features />} />
        <Route path="machines/:id/ai" element={<AIAnalysis />} />
        <Route path="machines/:id/maintenance" element={<Maintenance />} />
        <Route path="machines/:id/history" element={<History />} />
        <Route path="alerts" element={<Alerts />} />
        <Route path="sensors" element={<Sensors />} />
        <Route path="recordings" element={<Recordings />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}