import { LogOut, Inbox, Send, Mail, User, Sun, Moon, Settings } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { useState, useEffect, useRef } from 'react'
import type { User as UserType } from '../api/client'

interface LayoutProps {
  user: UserType
  children: React.ReactNode
  onLogout: () => void
}

export default function Layout({ user, children, onLogout }: LayoutProps) {
  const location = useLocation()
  const [highContrast, setHighContrast] = useState(() => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('vmail-high-contrast') === 'true'
    }
    return false
  })
  const contrastAnnounce = useRef<HTMLDivElement>(null)

  useEffect(() => {
    document.documentElement.setAttribute('data-high-contrast', String(highContrast))
    localStorage.setItem('vmail-high-contrast', String(highContrast))
    if (contrastAnnounce.current) {
      contrastAnnounce.current.textContent = highContrast ? 'High contrast mode enabled' : 'High contrast mode disabled'
    }
  }, [highContrast])

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: Mail },
    { path: '/inbox', label: 'Inbox', icon: Inbox },
    { path: '/compose', label: 'Compose', icon: Send },
  ]

  return (
    <div className="min-h-screen bg-gray-950 flex flex-col">
      <div ref={contrastAnnounce} aria-live="polite" aria-atomic="true" className="sr-only"></div>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="bg-gray-900 border-b border-gray-800" role="banner">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16 sm:h-20">
            <Link to="/dashboard" className="flex items-center gap-3 text-white no-underline" aria-label="VMAIL Home">
              <Mail className="w-8 h-8 text-vmail-400" aria-hidden="true" />
              <span className="text-accessible-xl font-bold tracking-tight">
                V<span className="text-vmail-400">MAIL</span>
              </span>
            </Link>

            <nav className="hidden md:flex items-center gap-1" aria-label="Main navigation">
              {navItems.map((item) => {
                const isActive = location.pathname === item.path
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    className={`flex items-center gap-2 px-4 py-2 rounded-xl text-accessible-base font-medium transition-colors
                      ${isActive
                        ? 'bg-vmail-600/20 text-vmail-300'
                        : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                      }`}
                    aria-current={isActive ? 'page' : undefined}
                  >
                    <item.icon className="w-5 h-5" aria-hidden="true" />
                    {item.label}
                  </Link>
                )
              })}
            </nav>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setHighContrast(!highContrast)}
                className="btn-secondary py-2 px-3"
                aria-label={highContrast ? 'Disable high contrast' : 'Enable high contrast'}
                title={highContrast ? 'High contrast on' : 'High contrast off'}
              >
                {highContrast ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
              </button>

              <div className="hidden sm:flex items-center gap-2 text-gray-400">
                <User className="w-5 h-5" aria-hidden="true" />
                <span className="text-accessible-base">{user.full_name}</span>
              </div>

              <button
                onClick={onLogout}
                className="btn-secondary flex items-center gap-2 py-2 px-4"
                aria-label={`Logout ${user.full_name}`}
              >
                <LogOut className="w-5 h-5" aria-hidden="true" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          </div>

          <nav className="md:hidden flex items-center gap-1 pb-3" aria-label="Mobile navigation">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex-1 text-center px-3 py-2 rounded-lg text-sm font-medium transition-colors
                    ${isActive
                      ? 'bg-vmail-600/20 text-vmail-300'
                      : 'text-gray-400 hover:text-gray-200'
                    }`}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <item.icon className="w-5 h-5 mx-auto mb-0.5" aria-hidden="true" />
                  {item.label}
                </Link>
              )
            })}
          </nav>
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-6 sm:py-8" role="main">
        {children}
      </main>

      <footer className="border-t border-gray-800 py-4 text-center text-gray-500 text-sm" role="contentinfo">
        VMAIL &copy; {new Date().getFullYear()} &mdash; Voice Email for Visually Impaired
      </footer>
    </div>
  )
}
