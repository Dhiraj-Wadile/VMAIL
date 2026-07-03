import { useState, useEffect, useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Mail, Scan } from 'lucide-react'
import { useVoice } from '../hooks/useVoice'
import FaceScanner from '../components/FaceScanner'
import type { User } from '../api/client'

interface LoginProps {
  onLogin: (user: User, token: string) => void
}

type LoginStep = 'welcome' | 'face_login'

export default function Login({ onLogin }: LoginProps) {
  const navigate = useNavigate()
  const [step, setStep] = useState<LoginStep>('welcome')
  const [error, setError] = useState('')
  const { speak } = useVoice()
  const welcomed = useRef(false)

  useEffect(() => {
    if (!welcomed.current) {
      const timer = setTimeout(() => {
        speak('Welcome to VMAIL. Look at the camera to login, or create a new account.')
        welcomed.current = true
      }, 800)
      return () => clearTimeout(timer)
    }
  }, [speak])

  const handleFaceLoginSuccess = (token: string, user: User, _confidence: number) => {
    onLogin(user, token)
    speak(`Welcome back, ${user.full_name}. You can say help for voice commands.`)
    navigate('/dashboard')
  }

  const getStatusText = () => {
    if (error) return `Error: ${error}`
    if (step === 'face_login') return 'Face recognition in progress'
    return ''
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12 bg-gray-950">
      <div aria-live="assertive" aria-atomic="true" className="sr-only">
        {getStatusText()}
      </div>

      <div className="w-full max-w-md animate-fade-in-up">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-vmail-600/20 mb-4 ring-2 ring-vmail-500/30">
            <Mail className="w-10 h-10 text-vmail-400" aria-hidden="true" />
          </div>
          <h1 className="text-3xl font-bold text-white">Welcome to VMAIL</h1>
          <p className="text-gray-400 mt-2 text-accessible-base">
            Voice-powered email for visually impaired users
          </p>
        </div>

        {step === 'welcome' && (
          <div className="card space-y-6 text-center">
            <div className="py-6">
              <Scan className="w-16 h-16 text-vmail-400 mx-auto mb-4" aria-hidden="true" />
              <p className="text-gray-300 text-accessible-lg mb-6">
                Look at the camera to login
              </p>
              <div className="space-y-3">
                <button
                  onClick={() => {
                    speak('Starting face recognition. Look at the camera.')
                    setStep('face_login')
                  }}
                  className="btn-primary flex items-center gap-3 mx-auto w-full max-w-xs justify-center"
                >
                  <Scan className="w-5 h-5" aria-hidden="true" />
                  Login with Face
                </button>
                <p className="text-gray-500 text-accessible-base">
                  New here?{' '}
                  <Link to="/register" className="text-vmail-400 hover:text-vmail-300 font-medium underline">
                    Create an account
                  </Link>
                </p>
              </div>
            </div>
          </div>
        )}

        {step === 'face_login' && (
          <div className="card space-y-6">
            <h2 className="text-xl font-semibold text-white text-center">Face Login</h2>
            {error && (
              <div className="bg-red-900/30 border border-red-800 rounded-xl p-4" role="alert">
                <p className="text-red-400 text-accessible-base">{error}</p>
              </div>
            )}
            <FaceScanner
              mode="login"
              onLogin={handleFaceLoginSuccess}
              onFallback={() => { setStep('welcome'); setError('') }}
              onGoToRegister={() => navigate('/register')}
            />
            <button
              onClick={() => setStep('welcome')}
              className="btn-secondary w-full"
            >
              Back
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
