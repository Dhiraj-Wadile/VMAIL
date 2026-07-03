import { Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from './hooks/useAuth'
import Layout from './components/Layout'
import VoiceNavigation from './components/VoiceNavigation'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Inbox from './pages/Inbox'
import Compose from './pages/Compose'
import type { User } from './api/client'

function AuthenticatedApp({ user, onLogout }: { user: User; onLogout: () => void }) {
  const navigate = useNavigate()

  const routeMap: Record<string, string> = {
    compose: '/compose',
    inbox: '/inbox',
    dashboard: '/dashboard',
  }

  return (
    <>
      <Layout user={user} onLogout={onLogout}>
        <Routes>
          <Route path="/dashboard" element={<Dashboard user={user} />} />
          <Route path="/inbox" element={<Inbox />} />
          <Route path="/compose" element={<Compose />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Layout>
      <VoiceNavigation
        onNavigate={(page) => navigate(routeMap[page] || '/dashboard')}
        onCommand={(action) => { if (action === 'logout') onLogout() }}
      />
    </>
  )
}

function UnauthenticatedApp({ onLogin }: { onLogin: (user: User, token: string) => void }) {
  return (
    <Routes>
      <Route path="/login" element={<Login onLogin={onLogin} />} />
      <Route path="/register" element={<Register onLogin={onLogin} />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}

export default function App() {
  const { user, loading, loginUser, logout } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-vmail-500/30 border-t-vmail-500 rounded-full animate-spin" />
          <p className="text-gray-400 text-accessible-base">Loading...</p>
        </div>
      </div>
    )
  }

  if (user) {
    return <AuthenticatedApp user={user} onLogout={logout} />
  }

  return <UnauthenticatedApp onLogin={loginUser} />
}
