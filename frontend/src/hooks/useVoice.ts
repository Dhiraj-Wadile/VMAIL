import { useState, useCallback, useRef } from 'react'

const LANGUAGE_MAP: Record<string, string> = {
  english: 'en-US',
  hindi: 'hi-IN',
  marathi: 'mr-IN',
  'en-US': 'en-US',
  'hi-IN': 'hi-IN',
  'mr-IN': 'mr-IN',
}

export function useVoice(language = 'en-US') {
  const [isListening, setIsListening] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [currentLanguage, setCurrentLanguage] = useState(language)
  const recognitionRef = useRef<SpeechRecognition | null>(null)

  const resolveLanguage = useCallback((lang: string): string => {
    return LANGUAGE_MAP[lang.toLowerCase()] || lang
  }, [])

  const speak = useCallback((text: string) => {
    if (!('speechSynthesis' in window)) {
      console.warn('Speech synthesis not supported')
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.rate = 0.9
    utterance.pitch = 1.0
    utterance.volume = 1.0
    utterance.lang = currentLanguage

    const voices = window.speechSynthesis.getVoices()
    const matchingVoice = voices.find((v) => v.lang.startsWith(currentLanguage.split('-')[0]))
    if (matchingVoice) {
      utterance.voice = matchingVoice
    }

    window.speechSynthesis.speak(utterance)
  }, [currentLanguage])

  const switchLanguage = useCallback((newLanguage: string) => {
    const resolved = resolveLanguage(newLanguage)
    setCurrentLanguage(resolved)
    return resolved
  }, [resolveLanguage])

  const startListening = useCallback(
    (onResult?: (text: string) => void, onEnd?: () => void): Promise<string> => {
      return new Promise((resolve, reject) => {
        const SpeechRecognitionAPI =
          window.SpeechRecognition || window.webkitSpeechRecognition

        if (!SpeechRecognitionAPI) {
          const err = 'Speech recognition not supported'
          setError(err)
          reject(new Error(err))
          return
        }

        const recognition = new SpeechRecognitionAPI()
        recognition.continuous = false
        recognition.interimResults = false
        recognition.lang = currentLanguage

        let settled = false

        recognition.onstart = () => {
          setIsListening(true)
          setError(null)
        }

        recognition.onresult = (event: SpeechRecognitionEvent) => {
          const text = event.results[0][0].transcript.toLowerCase()
          settled = true
          onResult?.(text)
          resolve(text)
        }

        recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
          setError(event.error)
          setIsListening(false)
          if (!settled) {
            settled = true
            reject(new Error(event.error))
          }
        }

        recognition.onend = () => {
          setIsListening(false)
          if (!settled) {
            settled = true
            reject(new Error('No speech detected'))
          }
          onEnd?.()
        }

        recognitionRef.current = recognition
        recognition.start()
      })
    },
    [currentLanguage],
  )

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop()
      } catch {
        // already stopped
      }
      setIsListening(false)
    }
  }, [])

  return {
    isListening,
    error,
    speak,
    startListening,
    stopListening,
    currentLanguage,
    switchLanguage,
  }
}
