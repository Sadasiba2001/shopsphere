import { createContext } from 'react'

import type { Role, User } from '../types'

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated'

export interface AuthContextValue {
  user: User | null
  status: AuthStatus
  sessionExpired: boolean
  login: (email: string, password: string, allowedRoles?: Role[]) => Promise<User>
  loginWithGoogle: (idToken: string) => Promise<User>
  logout: () => void
  setUser: (user: User) => void
}

export const ROLE_NOT_ALLOWED_STATUS = 403

export const AuthContext = createContext<AuthContextValue | null>(null)
