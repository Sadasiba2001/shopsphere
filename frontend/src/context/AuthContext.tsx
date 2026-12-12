import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { ApiError, getTokens, SESSION_EXPIRED_EVENT } from '../services/api'
import * as authService from '../services/authService'
import type { Role, User } from '../types'
import { AuthContext, ROLE_NOT_ALLOWED_STATUS, type AuthStatus } from './authState'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUserState] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>(() => (getTokens() ? 'loading' : 'unauthenticated'))
  const [sessionExpired, setSessionExpired] = useState(false)

  useEffect(() => {
    if (!getTokens()) {
      return
    }
    let active = true
    authService
      .getProfile()
      .then((profile) => {
        if (active) {
          setUserState(profile)
          setStatus('authenticated')
        }
      })
      .catch((error: unknown) => {
        if (!active) {
          return
        }
        if (error instanceof ApiError && error.status !== 0) {
          authService.logout()
        }
        setUserState(null)
        setStatus('unauthenticated')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    const handleSessionExpired = () => {
      setUserState(null)
      setStatus('unauthenticated')
      setSessionExpired(true)
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, handleSessionExpired)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, handleSessionExpired)
  }, [])

  const acceptUser = useCallback((loggedInUser: User, allowedRoles?: Role[]) => {
    if (allowedRoles && !allowedRoles.includes(loggedInUser.role)) {
      authService.logout()
      throw new ApiError(ROLE_NOT_ALLOWED_STATUS, "This account doesn't have access here.")
    }
    setUserState(loggedInUser)
    setStatus('authenticated')
    setSessionExpired(false)
    return loggedInUser
  }, [])

  const login = useCallback(
    async (email: string, password: string, allowedRoles?: Role[]) =>
      acceptUser(await authService.login(email, password), allowedRoles),
    [acceptUser],
  )

  const loginWithGoogle = useCallback(
    async (idToken: string) => acceptUser(await authService.loginWithGoogle(idToken)),
    [acceptUser],
  )

  const logout = useCallback(() => {
    authService.logout()
    setUserState(null)
    setStatus('unauthenticated')
  }, [])

  const setUser = useCallback((updatedUser: User) => setUserState(updatedUser), [])

  const value = useMemo(
    () => ({ user, status, sessionExpired, login, loginWithGoogle, logout, setUser }),
    [user, status, sessionExpired, login, loginWithGoogle, logout, setUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
