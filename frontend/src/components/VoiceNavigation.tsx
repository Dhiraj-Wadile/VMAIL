import { useState, useEffect, useCallback, useRef } from 'react'
import { Mic, MicOff, HelpCircle } from 'lucide-react'
import { useVoice } from '../hooks/useVoice'
import { sendVoiceCommand } from '../api/client'

interface VoiceNavigationProps {
  onNavigate: (page: string) => void
  onCommand: (action: string, data?: Record<string, unknown>) => void
}

const HELP_MESSAGE = `Available commands:
Say compose mail to write a new email.
Say check inbox to hear your emails.
Say delete mail to remove an email.
Say search followed by keywords to find emails.
Say reply to respond to an email.
Say settings to change preferences.
Say switch to Hindi, Marathi, or English for language change.
Say logout to sign out.
Press Control M anytime for voice command.`

export default function VoiceNavigation({ onNavigate, onCommand }: VoiceNavigationProps) {
  const { isListening, speak, startListening, stopListening } = useVoice()
  const [feedback, setFeedback] = useState<string | null>(null)
  const onNavigateRef = useRef(onNavigate)
  const onCommandRef = useRef(onCommand)
  onNavigateRef.current = onNavigate
  onCommandRef.current = onCommand

  const handleVoiceToggle = useCallback(async () => {
    if (isListening) {
      stopListening()
      return
    }

    try {
      await startListening(
        async (recognizedText) => {
          setFeedback(`You said: "${recognizedText}"`)
          try {
            const res = await sendVoiceCommand(recognizedText)
            speak(res.text)
            setFeedback(res.text)

            if (res.action === 'navigate' && res.data?.page) {
              onNavigateRef.current(res.data.page as string)
            } else if (res.action === 'logout') {
              onCommandRef.current('logout')
            } else if (res.action === 'search' && res.data?.query) {
              onNavigateRef.current('inbox')
            }
          } catch {
            speak('Command failed. Please try again.')
          }
        },
        () => setFeedback(null),
      )
    } catch (err) {
      const msg = 'Microphone unavailable'
      setFeedback(msg)
      speak(msg)
    }
  }, [isListening, speak, startListening, stopListening])

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'm') {
        e.preventDefault()
        handleVoiceToggle()
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [handleVoiceToggle])

  return (
    <div className="fixed bottom-6 right-6 flex flex-col items-end gap-3 z-50">
      {feedback && (
        <div className="card max-w-sm animate-fade-in" role="status" aria-live="polite">
          <p className="text-gray-200 text-accessible-base">{feedback}</p>
        </div>
      )}
      <div className="flex items-center gap-3">
        <button
          onClick={() => {
            speak(HELP_MESSAGE)
            setFeedback('Help: voice commands available')
          }}
          className="voice-btn"
          aria-label="Voice commands help"
          title="Voice commands help"
        >
          <HelpCircle className="w-6 h-6" />
          <span className="sr-only">Help</span>
        </button>
        <button
          onClick={handleVoiceToggle}
          className={`${isListening ? 'voice-btn-active animate-pulse' : 'voice-btn'} w-16 h-16`}
          aria-label={isListening ? 'Stop listening' : 'Start voice command (Ctrl+M)'}
          title={isListening ? 'Listening... click to stop' : 'Voice command (Ctrl+M)'}
        >
          {isListening ? (
            <MicOff className="w-8 h-8" />
          ) : (
            <Mic className="w-8 h-8" />
          )}
        </button>
      </div>
    </div>
  )
}
