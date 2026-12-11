import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'

import { PageLoader } from '../../components/common/PageLoader'
import { useAuth } from '../../hooks/useAuth'
import { homePathFor } from '../../utils/homePath'

export function GuestOnly({ children }: { children: ReactNode }) {
  const { status, user } = useAuth()
  if (status === 'loading') {
    return <PageLoader fullPage />
  }
  if (status === 'authenticated' && user) {
    return <Navigate to={homePathFor(user.role)} replace />
  }
  return children
}
