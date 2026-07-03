import { useState, useRef, useEffect, useCallback } from 'react'
import { Camera, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'
import { useCamera } from './Camera'
import { useVoice } from '../hooks/useVoice'

interface FaceScannerProps {
  mode: 'login' | 'register'
  onLogin?: (token: string, user: import('../api/client').User, confidence: number) => void
  onRegisterComplete?: (frames: string[]) => void
  onFallback?: () => void
  onGoToRegister?: () => void
}

export default function FaceScanner({
  mode,
  onLogin,
  onRegisterComplete,
  onFallback,
  onGoToRegister,
}: FaceScannerProps) {
  const { videoRef, canvasRef, isActive, error: cameraError, start, stop, capture, detectFace } = useCamera()
  const { speak } = useVoice()
  const [step, setStep] = useState<'init' | 'countdown' | 'capturing' | 'processing' | 'success' | 'error'>('init')
  const [error, setError] = useState<string | null>(null)
  const [isUnregistered, setIsUnregistered] = useState(false)
  const [countdown, setCountdown] = useState(0)
  const [photoCount, setPhotoCount] = useState(0)
  const [faceDetected, setFaceDetected] = useState(false)
  const cancelled = useRef(false)
  const maxFrames = mode === 'register' ? 5 : 1

  useEffect(() => {
    cancelled.current = false
    return () => { cancelled.current = true; stop() }
  }, [stop])

  // Face detection
  useEffect(() => {
    if (!isActive || step === 'capturing' || step === 'processing' || step === 'success' || step === 'error') return
    const id = setInterval(() => { if (!cancelled.current) setFaceDetected(detectFace()) }, 300)
    return () => clearInterval(id)
  }, [isActive, step, detectFace])

  // Start camera
  useEffect(() => { start() }, [start])

  // Camera active -> countdown
  useEffect(() => {
    if (!isActive || step !== 'init') return
    setStep('countdown')
    setCountdown(2)
  }, [isActive, step])

  // Countdown
  useEffect(() => {
    if (step !== 'countdown') return
    const t = setTimeout(() => {
      if (cancelled.current) return
      if (countdown > 1) {
        setCountdown(countdown - 1)
      } else {
        setCountdown(0)
        setStep('capturing')
      }
    }, 700)
    return () => clearTimeout(t)
  }, [step, countdown])

  // Capture — self-contained, no React state inside loop
  const doCapture = useCallback(async () => {
    cancelled.current = false

    if (mode === 'register') {
      const frames: string[] = []
      let fails = 0

      for (let i = 0; i < maxFrames; i++) {
        if (cancelled.current) return
        if (i > 0) await new Promise(r => setTimeout(r, 250))

        let frame: string | null = null
        for (let a = 0; a < 5; a++) {
          frame = capture()
          if (frame) break
          await new Promise(r => setTimeout(r, 100))
        }

        if (frame) {
          frames.push(frame)
          setPhotoCount(frames.length)
          fails = 0
        } else {
          fails++
          if (fails >= 3) {
            setError('Could not capture. Check lighting.')
            setStep('error')
            return
          }
          i--
          await new Promise(r => setTimeout(r, 200))
        }
      }

      // Capture done — stop camera, call parent
      stop()
      setStep('success')

      // Call parent OUTSIDE of React state — guaranteed to run
      setTimeout(() => {
        console.log('[FaceScanner] Calling onRegisterComplete with', frames.length, 'frames')
        onRegisterComplete?.(frames)
      }, 100)

    } else {
      // Login: single capture
      let frame: string | null = null
      for (let a = 0; a < 10; a++) {
        frame = capture()
        if (frame) break
        await new Promise(r => setTimeout(r, 200))
      }

      if (!frame) {
        setError('Could not capture photo.')
        setStep('error')
        return
      }

      stop()
      setStep('processing')

      try {
        const { loginWithFace } = await import('../api/client')
        const res = await loginWithFace(frame)
        if (cancelled.current) return
        setStep('success')
        setTimeout(() => {
          onLogin?.(res.access_token, res.user, res.confidence)
        }, 100)
      } catch (err: unknown) {
        if (cancelled.current) return
        const axiosErr = err as { response?: { data?: { detail?: string } } }
        const detail = axiosErr?.response?.data?.detail || 'Face not recognized'
        if (detail.includes('No registered faces')) {
          setIsUnregistered(true)
          setError('No account found.')
        } else {
          setError(detail)
        }
        setStep('error')
      }
    }
  }, [mode, maxFrames, capture, stop, onRegisterComplete, onLogin])

  // Trigger capture when step becomes 'capturing'
  useEffect(() => {
    if (step === 'capturing') {
      doCapture()
    }
  }, [step, doCapture])

  const handleRetry = () => {
    cancelled.current = false
    setStep('init')
    setError(null)
    setIsUnregistered(false)
    setCountdown(0)
    setPhotoCount(0)
    setTimeout(() => start(), 200)
  }

  return (
    <div className="space-y-4">
      <div className="relative rounded-xl overflow-hidden bg-gray-800 aspect-[4/3]">
        <video
          ref={videoRef}
          className={`w-full h-full object-cover ${!isActive ? 'hidden' : ''}`}
          style={{ transform: 'scaleX(-1)' }}
          muted
          playsInline
          aria-label="Camera feed"
        />
        <canvas ref={canvasRef} className="hidden" aria-hidden="true" />

        {isActive && (step === 'init' || step === 'countdown') && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className={`w-40 h-48 border-2 rounded-full transition-all duration-300 ${faceDetected ? 'border-green-400 shadow-lg shadow-green-400/30' : 'border-white/40'}`} style={{ marginTop: '-5%' }} />
            <div className="absolute bottom-4 left-0 right-0 text-center">
              <span className={`text-sm font-medium ${faceDetected ? 'text-green-400' : 'text-yellow-400'}`}>
                {faceDetected ? 'Face detected' : 'Position your face in the oval'}
              </span>
            </div>
          </div>
        )}

        {step === 'countdown' && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-7xl font-bold text-white">{countdown}</div>
          </div>
        )}

        {step === 'capturing' && (
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="text-center">
              <div className="text-2xl font-semibold text-vmail-400 mb-4">
                {mode === 'register' ? `Capturing ${photoCount + 1} of ${maxFrames}...` : 'Scanning...'}
              </div>
              {mode === 'register' && (
                <div className="flex gap-2 justify-center">
                  {Array.from({ length: maxFrames }).map((_, i) => (
                    <div key={i} className={`w-3 h-3 rounded-full ${i < photoCount ? 'bg-green-400' : 'bg-gray-600'}`} />
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {step === 'processing' && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900/80">
            <div className="text-center">
              <Loader2 className="w-12 h-12 text-vmail-400 mx-auto mb-3 animate-spin" />
              <p className="text-white">Recognizing your face...</p>
            </div>
          </div>
        )}

        {step === 'success' && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900/80">
            <div className="text-center">
              <CheckCircle className="w-16 h-16 text-green-400 mx-auto mb-3" />
              <p className="text-white text-lg font-semibold">{mode === 'register' ? 'Face Registered!' : 'Face Recognized!'}</p>
            </div>
          </div>
        )}

        {step === 'error' && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900/80">
            <div className="text-center p-4">
              <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-3" />
              <p className="text-white mb-4">{error}</p>
              <div className="flex gap-3 justify-center">
                {isUnregistered && onGoToRegister ? (
                  <button onClick={onGoToRegister} className="btn-primary">Register Face</button>
                ) : (
                  <button onClick={handleRetry} className="btn-primary">Try Again</button>
                )}
                {onFallback && <button onClick={onFallback} className="btn-secondary">Go Back</button>}
              </div>
            </div>
          </div>
        )}

        {step === 'init' && !isActive && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <Camera className="w-16 h-16 text-gray-500 mx-auto mb-4" />
              <p className="text-gray-400 mb-4">{cameraError || 'Initializing camera...'}</p>
              {cameraError && <button onClick={start} className="btn-primary">Start Camera</button>}
            </div>
          </div>
        )}
      </div>

      {step === 'init' && isActive && (
        <p className="text-center text-gray-400">
          {mode === 'register' ? 'Hold still. Photos will be taken automatically.' : 'Look at the camera.'}
        </p>
      )}
    </div>
  )
}
