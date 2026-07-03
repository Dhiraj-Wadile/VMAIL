import { useRef, useState, useCallback, useEffect } from 'react'

export function useCamera() {
  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const offscreenCanvas = useRef(document.createElement('canvas'))
  const streamRef = useRef<MediaStream | null>(null)
  const [isActive, setIsActive] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop())
        streamRef.current = null
      }
    }
  }, [])

  const start = useCallback(async () => {
    try {
      setError(null)
      setIsActive(false)

      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop())
        streamRef.current = null
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      })
      streamRef.current = stream

      const video = videoRef.current
      if (!video) {
        setError('Video element not found')
        stream.getTracks().forEach((t) => t.stop())
        return false
      }

      video.srcObject = stream
      video.onloadeddata = () => {}
      video.load()

      await new Promise<void>((resolve) => {
        const check = () => {
          if (video.readyState >= 2 && video.videoWidth > 0) {
            resolve()
          } else {
            setTimeout(check, 100)
          }
        }
        check()
      })

      try {
        await video.play()
      } catch {
        video.muted = true
        video.volume = 0
        await video.play()
      }

      setIsActive(true)
      return true
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Camera access denied')
      return false
    }
  }, [])

  const stop = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    const video = videoRef.current
    if (video) { video.srcObject = null; try { video.load() } catch {} }
    setIsActive(false)
  }, [])

  const detectFace = useCallback((): boolean => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas || !streamRef.current) return false
    if (video.readyState < 2 || video.videoWidth === 0 || video.videoHeight === 0) return false

    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d', { willReadFrequently: true })
    if (!ctx) return false

    ctx.translate(canvas.width, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(video, 0, 0)
    ctx.setTransform(1, 0, 0, 1, 0, 0)

    const cx = Math.floor(canvas.width / 2)
    const cy = Math.floor(canvas.height / 2)
    const s = 50
    try {
      const d = ctx.getImageData(cx - s, cy - s, s * 2, s * 2).data
      let skin = 0
      const total = s * 2 * s * 2
      for (let i = 0; i < d.length; i += 16) {
        if (d[i] > 95 && d[i + 1] > 40 && d[i + 2] > 20 && d[i] > d[i + 1] && d[i] > d[i + 2] && Math.abs(d[i] - d[i + 1]) > 15) skin++
      }
      return skin > total * 0.12
    } catch { return false }
  }, [])

  const capture = useCallback((): string | null => {
    const video = videoRef.current
    if (!video || !streamRef.current) return null
    if (video.readyState < 2 || !video.videoWidth || !video.videoHeight) return null

    const w = video.videoWidth
    const h = video.videoHeight
    const canvas = offscreenCanvas.current
    canvas.width = w
    canvas.height = h
    const ctx = canvas.getContext('2d')
    if (!ctx) return null

    ctx.translate(w, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(video, 0, 0, w, h)
    ctx.setTransform(1, 0, 0, 1, 0, 0)

    const dataUrl = canvas.toDataURL('image/jpeg', 0.95)
    const base64 = dataUrl.split(',')[1]
    return base64 && base64.length > 500 ? base64 : null
  }, [])

  return { videoRef, canvasRef, isActive, error, start, stop, capture, detectFace }
}
