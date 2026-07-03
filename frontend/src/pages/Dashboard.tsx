import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Inbox, Send, Mail, AlertCircle, RefreshCw, MessageSquare, Scan, Globe } from 'lucide-react'
import { getEmailSummary, getFaceStatus } from '../api/client'
import { useVoice } from '../hooks/useVoice'
import type { EmailSummary, User as UserType } from '../api/client'

interface DashboardProps {
  user: UserType
}

export default function Dashboard({ user }: DashboardProps) {
  const navigate = useNavigate()
  const { speak, switchLanguage } = useVoice()
  const [summary, setSummary] = useState<EmailSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [faceRegistered, setFaceRegistered] = useState(false)
  const [languageMenuOpen, setLanguageMenuOpen] = useState(false)
  const hasSpokenWelcome = useRef(false)

  const fetchSummary = async () => {
    setLoading(true)
    try {
      const data = await getEmailSummary()
      setSummary(data)
      if (!hasSpokenWelcome.current) {
        speak(`Welcome, ${user.full_name.split(' ')[0]}. You have ${data.total} total emails and ${data.unread} unread.`)
        hasSpokenWelcome.current = true
      }
    } catch {
      if (!hasSpokenWelcome.current) {
        speak(`Welcome, ${user.full_name.split(' ')[0]}. Could not load email summary.`)
        hasSpokenWelcome.current = true
      }
    } finally {
      setLoading(false)
    }
  }

  const checkFaceStatus = async () => {
    try {
      const status = await getFaceStatus()
      setFaceRegistered(status.registered)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    fetchSummary()
    checkFaceStatus()
  }, [])

  const handleLanguageSwitch = (lang: string) => {
    const resolved = switchLanguage(lang)
    speak(`Language switched to ${lang}`)
    setLanguageMenuOpen(false)
  }

  const stats = [
    {
      label: 'Total Emails',
      value: summary?.total ?? 0,
      icon: Mail,
      color: 'text-blue-400 bg-blue-600/10',
    },
    {
      label: 'Unread',
      value: summary?.unread ?? 0,
      icon: AlertCircle,
      color: 'text-yellow-400 bg-yellow-600/10',
    },
    {
      label: 'Inbox',
      value: 'View',
      icon: Inbox,
      color: 'text-green-400 bg-green-600/10',
      action: () => navigate('/inbox'),
    },
    {
      label: 'Compose',
      value: 'New',
      icon: Send,
      color: 'text-purple-400 bg-purple-600/10',
      action: () => navigate('/compose'),
    },
  ]

  const quickActions = [
    {
      title: 'Check Inbox',
      description: 'Read your latest emails with voice playback',
      icon: Inbox,
      onClick: () => navigate('/inbox'),
    },
    {
      title: 'Compose Email',
      description: 'Send a new email using voice, keyboard, or AI',
      icon: Send,
      onClick: () => navigate('/compose'),
    },
    {
      title: 'Voice Help',
      description: 'Click the mic button or press Ctrl+M and say "help"',
      icon: MessageSquare,
      onClick: () => speak('You can say: compose mail, check inbox, delete mail, search emails, reply, switch language, or logout. Press Control M for voice command.'),
    },
    {
      title: faceRegistered ? 'Face Login Active' : 'Register Face',
      description: faceRegistered ? 'Your face is registered for quick login' : 'Set up face recognition login',
      icon: Scan,
      onClick: () => {
        if (faceRegistered) {
          speak('Face login is already active. You can login with your face.')
        } else {
          speak('Navigate to settings to register your face.')
          navigate('/login')
        }
      },
    },
    {
      title: 'Switch Language',
      description: 'Change language: English, Hindi, or Marathi',
      icon: Globe,
      onClick: () => setLanguageMenuOpen(!languageMenuOpen),
    },
  ]

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">
            Welcome, {user.full_name.split(' ')[0]}
          </h1>
          <p className="text-gray-400 mt-1 text-accessible-base">
            Your voice-powered email center
          </p>
        </div>
        <button
          onClick={fetchSummary}
          disabled={loading}
          className="btn-secondary py-2 px-3"
          aria-label="Refresh email summary"
        >
          <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {languageMenuOpen && (
        <div className="card animate-fade-in">
          <p className="text-gray-400 text-accessible-base mb-3">Select language:</p>
          <div className="flex gap-3">
            <button onClick={() => handleLanguageSwitch('english')} className="btn-primary">English</button>
            <button onClick={() => handleLanguageSwitch('hindi')} className="btn-secondary">Hindi</button>
            <button onClick={() => handleLanguageSwitch('marathi')} className="btn-secondary">Marathi</button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            onClick={stat.action}
            className={`card transition-all ${stat.action ? 'cursor-pointer hover:bg-gray-800/80' : ''}`}
            role={stat.action ? 'button' : 'article'}
            tabIndex={stat.action ? 0 : undefined}
            onKeyDown={stat.action ? (e) => { if (e.key === 'Enter' || e.key === ' ') stat.action() } : undefined}
            aria-label={stat.action ? `${stat.label}: click to ${stat.label.toLowerCase()}` : `${stat.label}: ${stat.value}`}
          >
            <div className={`inline-flex p-3 rounded-xl ${stat.color} mb-4`}>
              <stat.icon className="w-6 h-6" aria-hidden="true" />
            </div>
            <p className="text-2xl font-bold text-white">
              {typeof stat.value === 'number' ? stat.value : stat.value}
            </p>
            <p className="text-gray-400 text-accessible-base">{stat.label}</p>
          </div>
        ))}
      </div>

      <div>
        <h2 className="text-xl font-semibold text-white mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {quickActions.map((action) => (
            <button
              key={action.title}
              onClick={action.onClick}
              className="card text-left hover:bg-gray-800/80 transition-all"
              aria-label={`${action.title}: ${action.description}`}
            >
              <action.icon className="w-6 h-6 text-vmail-400 mb-3" aria-hidden="true" />
              <h3 className="text-lg font-semibold text-white">{action.title}</h3>
              <p className="text-gray-400 text-sm mt-1">{action.description}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
