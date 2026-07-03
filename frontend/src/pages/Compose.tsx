import { useState, useRef, useEffect, useCallback } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Send, Mic, CheckCircle } from 'lucide-react'
import { sendEmail } from '../api/client'
import { useVoice } from '../hooks/useVoice'

type ComposeStep = 'to' | 'subject' | 'body' | 'confirm' | 'sending' | 'sent' | 'error'

const cleanEmail = (text: string): string => {
  return text
    .replace(/\s+at\s+/g, '@')
    .replace(/\s+dot\s+/g, '.')
    .replace(/\s+/g, '')
    .replace(/^to\s+/i, '')
    .toLowerCase()
}

export default function Compose() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { speak, startListening, isListening } = useVoice()
  const [step, setStep] = useState<ComposeStep>('to')
  const [to, setTo] = useState(searchParams.get('to') || '')
  const [subject, setSubject] = useState(searchParams.get('subject') || '')
  const [body, setBody] = useState('')
  const [error, setError] = useState('')
  const mounted = useRef(true)
  const stepRef = useRef(step)
  stepRef.current = step

  useEffect(() => { return () => { mounted.current = false } }, [])

  const listenAndCollect = useCallback(async (prompt: string): Promise<string | null> => {
    await speak(prompt)
    try {
      const text = await startListening()
      if (!mounted.current) return null
      return text.trim()
    } catch {
      window.speechSynthesis.cancel()
      if (!mounted.current) return null
      return null
    }
  }, [speak, startListening])

  const startVoiceCompose = useCallback(async () => {
    // Step 1: Get recipient
    let recipient = to
    if (!recipient) {
      setStep('to')
      const r = await listenAndCollect('Say the email address of the recipient.')
      if (!r || !mounted.current) return
      recipient = cleanEmail(r)
      setTo(recipient)
    }
    speak(`Recipient is ${recipient}`)

    // Step 2: Get subject
    let sub = subject
    if (!sub) {
      setStep('subject')
      const s = await listenAndCollect('Say the subject of your email.')
      if (!s || !mounted.current) return
      sub = s
      setSubject(sub)
    }
    speak(`Subject is ${sub}`)


    // Step 3: Get message
    setStep('body')
    const msg = await listenAndCollect('Now say your message.')
    if (!msg || !mounted.current) return
    setBody(msg)
    speak('Message captured.')

    // Step 4: Confirm and send
    setStep('confirm')
    speak(`Ready to send. To ${recipient}, subject ${sub}. Say send to confirm, or say cancel.`)
    try {
      const confirmation = await startListening()
      if (!mounted.current) return
      if (confirmation.toLowerCase().includes('send') || confirmation.toLowerCase().includes('yes') || confirmation.toLowerCase().includes('confirm')) {
        setStep('sending')
        await sendEmail(recipient, sub, msg)
        if (!mounted.current) return
        setStep('sent')
        speak('Email sent successfully!')
        setTimeout(() => navigate('/inbox'), 2000)
      } else {
        speak('Email cancelled.')
        navigate('/dashboard')
      }
    } catch {
      if (!mounted.current) return
      setStep('error')
      setError('Failed to send email')
      speak('Failed to send email. Please try again.')
    }
  }, [to, subject, speak, listenAndCollect, startListening, navigate, cleanEmail])

  useEffect(() => {
    const timer = setTimeout(() => {
      startVoiceCompose()
    }, 800)
    return () => clearTimeout(timer)
  }, [])

  const stepLabel = {
    to: 'Listening for recipient email...',
    subject: 'Listening for subject...',
    body: 'Listening for message...',
    confirm: 'Waiting for confirmation...',
    sending: 'Sending email...',
    sent: 'Email sent!',
    error: 'Error sending email',
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6 animate-fade-in">
      <div aria-live="assertive" aria-atomic="true" className="sr-only">
        {stepLabel[step]}
      </div>

      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-white">Compose Email</h1>
        <p className="text-gray-400 mt-1 text-accessible-base">
          Say recipient, subject, and message - I will send it for you
        </p>
      </div>

      <div className="card space-y-6">
        {/* Progress indicator */}
        <div className="flex items-center gap-2 text-sm">
          {(['to', 'subject', 'body', 'confirm'] as const).map((s, i) => (
            <div key={s} className="flex items-center gap-2">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${
                step === s ? 'bg-vmail-600 text-white' :
                ['to', 'subject', 'body', 'confirm'].indexOf(step) > i ? 'bg-green-600 text-white' :
                'bg-gray-800 text-gray-500'
              }`}>
                {['to', 'subject', 'body', 'confirm'].indexOf(step) > i ? '✓' : i + 1}
              </div>
              {i < 3 && <div className={`w-8 h-0.5 ${
                ['to', 'subject', 'body', 'confirm'].indexOf(step) > i ? 'bg-green-600' : 'bg-gray-800'
              }`} />}
            </div>
          ))}
        </div>

        {/* Mic status */}
        {(step === 'to' || step === 'subject' || step === 'body' || step === 'confirm') && (
          <div className="text-center py-8">
            <div className={`w-20 h-20 rounded-full mx-auto mb-4 flex items-center justify-center ${
              isListening ? 'bg-red-600/20 animate-pulse' : 'bg-vmail-600/20'
            }`}>
              <Mic className={`w-10 h-10 ${isListening ? 'text-red-400' : 'text-vmail-400'}`} />
            </div>
            <p className="text-gray-200 text-accessible-lg font-semibold">
              {step === 'to' && 'Say the recipient email address'}
              {step === 'subject' && 'Say the email subject'}
              {step === 'body' && 'Say your message'}
              {step === 'confirm' && 'Say "send" to confirm'}
            </p>
            <p className="text-gray-500 text-accessible-base mt-2">
              {isListening ? 'Listening...' : 'Starting...'}
            </p>
          </div>
        )}

        {/* Collected info display */}
        {to && (
          <div className="bg-gray-800 rounded-xl p-4">
            <p className="text-sm text-gray-400">To:</p>
            <p className="text-gray-200 text-accessible-base">{to}</p>
          </div>
        )}
        {subject && (
          <div className="bg-gray-800 rounded-xl p-4">
            <p className="text-sm text-gray-400">Subject:</p>
            <p className="text-gray-200 text-accessible-base">{subject}</p>
          </div>
        )}
        {body && (
          <div className="bg-gray-800 rounded-xl p-4">
            <p className="text-sm text-gray-400">Message:</p>
            <p className="text-gray-200 text-accessible-base">{body}</p>
          </div>
        )}

        {error && (
          <div className="bg-red-900/30 border border-red-800 rounded-xl p-4" role="alert">
            <p className="text-red-400 text-accessible-base">{error}</p>
          </div>
        )}

        {step === 'sending' && (
          <div className="text-center py-4">
            <div className="w-8 h-8 border-4 border-vmail-500/30 border-t-vmail-500 rounded-full animate-spin mx-auto mb-3" />
            <p className="text-gray-200 text-accessible-base">Sending email...</p>
          </div>
        )}

        {step === 'sent' && (
          <div className="text-center py-8">
            <CheckCircle className="w-16 h-16 text-green-400 mx-auto mb-4" />
            <p className="text-gray-200 text-accessible-lg font-semibold">Email Sent!</p>
          </div>
        )}

        {step === 'error' && (
          <button onClick={() => { setStep('to'); setError(''); startVoiceCompose() }} className="btn-primary w-full">
            Try Again
          </button>
        )}
      </div>
    </div>
  )
}
