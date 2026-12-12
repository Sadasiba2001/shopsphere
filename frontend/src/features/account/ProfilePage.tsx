import { flushSync } from 'react-dom'
import { useNavigate } from 'react-router-dom'

import { Badge } from '../../components/ui/Badge'
import { useAuth } from '../../hooks/useAuth'
import type { Role } from '../../types'
import { formatDate } from '../../utils/formatDate'
import { ChangePasswordForm } from './ChangePasswordForm'
import { DeleteAccountSection } from './DeleteAccountSection'
import { GoogleConnectionSection } from './GoogleConnectionSection'
import { ProfileForm } from './ProfileForm'

const ROLE_LABELS: Record<Role, string> = {
  ADMIN: 'Administrator',
  SELLER: 'Seller',
  CUSTOMER: 'Customer',
}

export function ProfilePage() {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()

  if (!user) {
    return null
  }

  const signOutWithNotice = (message: string) => {
    // Finish RequireRole's own redirect first, otherwise it replaces this one and the notice is lost.
    flushSync(logout)
    navigate('/login', { replace: true, state: { notice: message } })
  }

  return (
    <div className="stack">
      <div className="page-intro">
        <div className="page-header">
          <div>
            <h1 className="page-title">Profile and settings</h1>
          </div>
        </div>
      </div>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">Account</h2>
          <Badge tone="info">{ROLE_LABELS[user.role]}</Badge>
        </div>
        <dl className="detail-list">
          <dt>Email</dt>
          <dd>{user.email}</dd>
          <dt>Member since</dt>
          <dd>{formatDate(user.date_joined)}</dd>
        </dl>
        <p className="helper-text alert-note">Your email address and role can't be changed here.</p>
      </section>

      <div className="grid content-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Personal details</h2>
          </div>
          <ProfileForm user={user} onSaved={setUser} phoneRequired={user.role === 'SELLER'} />
        </section>

        <section className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Change password</h2>
              <p className="helper-text">You'll be signed out and asked to sign in with your new password.</p>
            </div>
          </div>
          <ChangePasswordForm onChanged={signOutWithNotice} />
        </section>
      </div>

      {user.role !== 'ADMIN' && <GoogleConnectionSection email={user.email} />}

      {user.role !== 'ADMIN' && <DeleteAccountSection role={user.role} onDeleted={signOutWithNotice} />}
    </div>
  )
}
