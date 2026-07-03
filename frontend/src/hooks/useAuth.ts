import { useState, useEffect, useCallback } from 'react'
import type { User } from '../api/client'
import { getProfile } from '../api/client'

export function useAuth() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('vmail_token')
    if (!token) {
      setLoading(false)
      return
    }

    const storedUser = localStorage.getItem('vmail_user')
    if (storedUser) {
      try {
        setUser(JSON.parse(storedUser))
      } catch {
        // ignore, fetch from server
      }
    }

    getProfile()
      .then((profile) => {
        setUser(profile)
        localStorage.setItem('vmail_user', JSON.stringify(profile))
      })
      .catch(() => {
        localStorage.removeItem('vmail_token')
        localStorage.removeItem('vmail_user')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const loginUser = useCallback((user: User, token: string) => {
    localStorage.setItem('vmail_token', token)
    localStorage.setItem('vmail_user', JSON.stringify(user))
    setUser(user)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('vmail_token')
    localStorage.removeItem('vmail_user')
    setUser(null)
  }, [])

  return { user, loading, loginUser, logout }
}
