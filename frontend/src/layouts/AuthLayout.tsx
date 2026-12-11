import { Outlet } from 'react-router-dom'

import { Logo } from '../components/common/Logo'

export function AuthLayout() {
  return (
    <main className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <Logo />
        </div>
        <Outlet />
      </div>
    </main>
  )
}
