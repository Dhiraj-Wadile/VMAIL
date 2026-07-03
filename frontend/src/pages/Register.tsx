import { useState, useRef, useEffect, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Mail, Mic, Scan, CheckCircle } from 'lucide-react'
import { registerWithFace } from '../api/client'
import { useVoice } from '../hooks/useVoice'
import FaceScanner from '../components/FaceScanner'
import type { AxiosError } from 'axios'

interface RegisterProps {
  onLogin: (user: import('../api/client').User, token: string) => void
}

interface ApiError {
  detail?: string
}

type RegStep = 'welcome' | 'face_scan' | 'voice_name' | 'confirm_name' | 'submitting' | 'done'

export default function Register({ onLogin }: RegisterProps) {
  const navigate = useNavigate()
  const { speak, startListening } = useVoice()
  const [step, setStep] = useState<RegStep>('welcome')
  const [fullName, setFullName] = useState('')
  const [capturedFrames, setCapturedFrames] = useState<string[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const cancelled = useRef(false)

  useEffect(() => {
    cancelled.current = false
    return () => { cancelled.current = true }
  }, [])

  // Face scan done → go to name step
  const handleFaceScanComplete = useCallback((frames: string[]) => {
    setCapturedFrames(frames)
    setTimeout(() => { if (!cancelled.current) setStep('voice_name') }, 300)
  }, [])

  // Listen for name when voice_name step
  useEffect(() => {
    if (step !== 'voice_name') return
    speak('Say your full name.')
    let alive = true
    ;(async () => {
      try {
        const text = await startListening()
        if (!alive || cancelled.current) return
        const name = text.trim()
        if (!name) {
          speak('No name heard. Try again.')
          return
        }
        setFullName(name)
        setStep('confirm_name')
      } catch {
        if (!alive || cancelled.current) return
        speak('Could not hear you. Try again.')
      }
    })()
    return () => { alive = false }
  }, [step]) // eslint-disable-line react-hooks/exhaustive-deps

  // Listen for confirmation when confirm_name step
  useEffect(() => {
    if (step !== 'confirm_name') return
    speak(`You said ${fullName}. Say OK to confirm, or say your name again.`)
    let alive = true
    ;(async () => {
      try {
        const text = await startListening()
        if (!alive || cancelled.current) return
        const answer = text.trim().toLowerCase()
        console.log('[Register] Confirm answer:', answer)

        // Check if user confirmed
        if (answer === 'ok' || answer === 'yes' || answer === 'okay' || answer === 'correct' || answer === 'right') {
          setStep('submitting')
          submitRegistration(fullName)
        } else if (answer.length > 0) {
          // User said a different name — use it
          setFullName(answer)
          setStep('confirm_name') // re-trigger confirm with new name
        } else {
          speak('Please say OK or your name.')
          setStep('confirm_name')
        }
      } catch {
        if (!alive || cancelled.current) return
        speak('Could not hear you. Try again.')
      }
    })()
    return () => { alive = false }
  }, [step]) // eslint-disable-line react-hooks/exhaustive-deps

  const submitRegistration = useCallback(async (name: string) => {
    if (!name || capturedFrames.length < 3) {
      setError('Something went wrong. Please try again.')
      setStep('face_scan')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await registerWithFace(capturedFrames, name)
      if (cancelled.current) return
      setStep('done')
      onLogin(res.user, res.access_token)
      speak(`Account created. Welcome, ${res.user.full_name}!`)
      setTimeout(() => navigate('/dashboard'), 2000)
    } catch (err: unknown) {
      if (cancelled.current) return
      const axiosErr = err as AxiosError<ApiError>
      setError(axiosErr?.response?.data?.detail || 'Registration failed')
      setStep('face_scan')
    } finally {
      setLoading(false)
    }
  }, [capturedFrames, onLogin, navigate, speak])

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12 bg-gray-950">
      <div className="w-full max-w-lg animate-fade-in-up">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-vmail-600/20 mb-4">
            <Mail className="w-8 h-8 text-vmail-400" />
          </div>
          <h1 className="text-3xl font-bold text-white">Create Account</h1>
          <p className="text-gray-400 mt-2">Face scan + your name = done</p>
        </div>

        {step === 'welcome' && (
          <div className="card text-center py-8">
            <Scan className="w-16 h-16 text-vmail-400 mx-auto mb-4" />
            <p className="text-gray-300 text-lg mb-6">Two steps: face scan, then your name</p>
            <button onClick={() => setStep('face_scan')} className="btn-primary px-8">
              <Scan className="w-5 h-5 inline mr-2" /> Start Registration
            </button>
          </div>
        )}

        {step === 'face_scan' && (
          <div className="card space-y-6">
            <h2 className="text-xl font-semibold text-white text-center">Register Your Face</h2>
            <FaceScanner
              mode="register"
              onRegisterComplete={handleFaceScanComplete}
              onFallback={() => setStep('welcome')}
            />
            <button onClick={() => setStep('welcome')} className="btn-secondary w-full">Back</button>
          </div>
        )}

        {step === 'voice_name' && (
          <div className="card text-center py-10">
            <Mic className="w-20 h-20 mx-auto mb-6 animate-pulse text-vmail-400" />
            <p className="text-gray-200 text-xl font-semibold mb-2">Say your full name</p>
            <p className="text-gray-500 text-sm">Microphone is active. Speak now.</p>
          </div>
        )}

        {step === 'confirm_name' && (
          <div className="card text-center py-10">
            <Mic className="w-16 h-16 mx-auto mb-4 text-vmail-400" />
            <p className="text-gray-400 mb-2">You said:</p>
            <p className="text-white text-2xl font-bold mb-4">{fullName}</p>
            <p className="text-gray-400 mb-6">Say <span className="text-green-400 font-semibold">OK</span> to confirm, or say your name again</p>
            <div className="flex gap-3 justify-center">
              <button onClick={() => { setStep('submitting'); submitRegistration(fullName) }} className="btn-primary">
                <CheckCircle className="w-4 h-4 inline mr-1" /> OK, Confirm
              </button>
              <button onClick={() => setStep('voice_name')} className="btn-secondary">
                <Mic className="w-4 h-4 inline mr-1" /> Say Name Again
              </button>
            </div>
          </div>
        )}

        {step === 'submitting' && (
          <div className="card text-center py-16">
            <div className="w-12 h-12 border-4 border-vmail-500/30 border-t-vmail-500 rounded-full animate-spin mx-auto mb-4" />
            <p className="text-gray-200 text-lg">Creating your account...</p>
          </div>
        )}

        {step === 'done' && (
          <div className="card text-center py-16">
            <CheckCircle className="w-16 h-16 text-green-400 mx-auto mb-4" />
            <p className="text-gray-200 text-lg font-semibold">Account Created!</p>
            <p className="text-gray-400 mt-2">Welcome to VMAIL</p>
          </div>
        )}

        {step === 'welcome' && (
          <p className="text-center text-gray-400 mt-6">
            Already have an account?{' '}
            <Link to="/login" className="text-vmail-400 hover:text-vmail-300 font-medium underline">Login with face</Link>
          </p>
        )}

        {error && (
          <div className="mt-4 bg-red-900/30 border border-red-800 rounded-xl p-4 text-center">
            <p className="text-red-400">{error}</p>
            <button onClick={() => { setError(''); setStep('face_scan') }} className="btn-primary mt-3">Try Again</button>
          </div>
        )}
      </div>
    </div>
  )
}
