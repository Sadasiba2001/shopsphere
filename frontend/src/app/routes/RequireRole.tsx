import type { ReactNode } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { PageLoader } from '../../components/common/PageLoader'
import { Button } from '../../components/ui/Button'
import { useAuth } from '../../hooks/useAuth'
import type { Role } from '../../types'
import { homePathFor, PANEL_ROLES } from '../../utils/homePath'

interface RequireRoleProps {
  roles: Role[]
  children: ReactNode
}

export function RequireRole({ roles, children }: RequireRoleProps) {
  const { status, user, logout } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return <PageLoader fullPage label="Checking your session" />
  }

  if (status === 'unauthenticated' || !user) {
    return <Navigate to="/login" replace state={{ from: { pathname: location.pathname, search: location.search } }} />
  }

  if (!roles.includes(user.role)) {
    return (
      <div className="full-page">
        <div className="card empty-state auth-card">
          <h1 className="section-title">You don't have access to this area</h1>
          <p>Your account can't open this section.</p>
          <div className="table-actions">
            <Link to={homePathFor(user.role)} className="btn btn-primary">
              {PANEL_ROLES.includes(user.role) ? 'Go to your dashboard' : 'Continue shopping'}
            </Link>
            <Button variant="secondary" onClick={logout}>
              Sign out
            </Button>
          </div>
        </div>
      </div>
    )
  }

  return children
}
