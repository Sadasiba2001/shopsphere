import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { DetailRow } from '../../../components/common/DetailRow'
import { EmailLink } from '../../../components/common/EmailLink'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { changeAccountStatus, getUser, type AccountAction } from '../../../services/adminUserService'
import { ApiError, errorMessage, fieldErrorsOf } from '../../../services/api'
import type { AdminUser, UserAdminAction } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { parseId } from '../../../utils/queryParams'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import { ACCOUNT_ACTION_CONFIG, ADMIN_ACTION_LABELS, availableAccountActions, ROLE_LABELS } from './accountStatus'
import { AccountStatusBadge } from './AccountStatusBadge'

const REASON_MAX_LENGTH = 1000

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

function StatusNotice({ user }: { user: AdminUser }) {
  if (user.account_status === 'ACTIVE') {
    return null
  }
  if (user.account_status === 'DELETED') {
    return (
      <Alert tone="info" title={`Deleted on ${formatDateTime(user.deleted_at)}`}>
        The name, email and phone number were removed from this account. Its orders and payments are kept. A deleted
        account can't be restored.
      </Alert>
    )
  }
  const title =
    user.account_status === 'SUSPENDED'
      ? `Suspended on ${formatDateTime(user.suspended_at)}`
      : 'This account is deactivated'
  return (
    <Alert tone="error" title={title}>
      <p className="text-pre-wrap">{user.status_reason || 'No reason was recorded.'}</p>
    </Alert>
  )
}

function ActionHistory({ actions }: { actions: UserAdminAction[] }) {
  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Account history</h2>
      </div>
      {actions.length === 0 ? (
        <p className="cell-secondary">No admin has changed this account.</p>
      ) : (
        <ol className="order-timeline">
          {actions.map((entry) => (
            <li key={entry.id} className="order-timeline-entry">
              <span className="cell-primary">{ADMIN_ACTION_LABELS[entry.action]}</span>
              <span className="cell-secondary">
                {formatDateTime(entry.created_at)}
                {entry.performed_by && ` · ${entry.performed_by.email}`}
              </span>
              {entry.reason && <span className="text-pre-wrap">{entry.reason}</span>}
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}

function UserDetail({ userId }: { userId: number }) {
  const { user: currentUser } = useAuth()
  const loadUser = useCallback(() => getUser(userId), [userId])
  const { data, error, errorStatus, loading, reload, setData } = useAsync(loadUser)
  const [pendingAction, setPendingAction] = useState<AccountAction | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<unknown>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  if (loading) {
    return <PageLoader label="Loading user" />
  }

  if (errorStatus === 404) {
    return <NotFound title="User not found" message={error ?? undefined} backTo="/admin/users" backLabel="Back to users" />
  }

  if (error || !data) {
    return (
      <LoadError title="We couldn't load this user." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const { user, actions } = data
  const name = formatName(user)
  const availableActions = availableAccountActions(user, currentUser?.id)
  const config = pendingAction ? ACCOUNT_ACTION_CONFIG[pendingAction] : null

  const openAction = (action: AccountAction) => {
    setActionError(null)
    setPendingAction(action)
  }

  const closeAction = () => {
    if (!submitting) {
      setPendingAction(null)
    }
  }

  const confirmAction = async (reason: string) => {
    if (!pendingAction) {
      return
    }
    setSubmitting(true)
    setActionError(null)
    try {
      const result = await changeAccountStatus(user.id, pendingAction, reason)
      setData(result.detail)
      setFeedback({ tone: 'success', message: result.message })
      setPendingAction(null)
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        setPendingAction(null)
        setFeedback({ tone: 'error', message: `${failure.message} The user has been refreshed.` })
        reload()
      } else {
        setActionError(failure)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/users">Users</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{name}</span>
          </>
        }
        title={name}
        badge={<AccountStatusBadge status={user.account_status} />}
        actions={
          availableActions.length > 0
            ? availableActions.map((action) => (
                <Button key={action} variant={ACCOUNT_ACTION_CONFIG[action].variant} onClick={() => openAction(action)}>
                  {ACCOUNT_ACTION_CONFIG[action].label}
                </Button>
              ))
            : undefined
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {user.is_protected && (
        <Alert tone="info" title="Protected account">
          Admin accounts can't be suspended or deactivated here.
        </Alert>
      )}

      <StatusNotice user={user} />

      <div className="grid content-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Account</h2>
          </div>
          <dl className="detail-list">
            <DetailRow label="User ID">{user.id}</DetailRow>
            <DetailRow label="Role">{ROLE_LABELS[user.role]}</DetailRow>
            <DetailRow label="Email">
              <EmailLink email={user.email} />
            </DetailRow>
            <DetailRow label="Phone">{user.phone || '—'}</DetailRow>
            <DetailRow label="Joined">{formatDateTime(user.date_joined)}</DetailRow>
            <DetailRow label="Last sign-in">{formatDateTime(user.last_login)}</DetailRow>
            {user.shop && (
              <DetailRow label="Shop">
                <Link to={`/admin/shops/${user.shop.id}`}>{user.shop.name}</Link>{' '}
                <ShopStatusBadge status={user.shop.approval_status} />
              </DetailRow>
            )}
            {user.role === 'CUSTOMER' && (
              <DetailRow label="Orders">
                <Link to={`/admin/orders?customer=${user.id}`}>View their orders</Link>
              </DetailRow>
            )}
          </dl>
        </section>
        <ActionHistory actions={actions} />
      </div>

      {config && (
        <ConfirmDialog
          title={config.label}
          message={config.describe(name)}
          confirmLabel={config.label}
          confirmVariant={config.variant}
          reasonField={{
            label: config.reasonLabel,
            maxLength: REASON_MAX_LENGTH,
            optional: config.reasonOptional,
            requiredMessage: 'Enter a reason. It is kept in the account history.',
          }}
          submitting={submitting}
          error={actionError ? errorMessage(actionError) : null}
          reasonError={fieldErrorsOf(actionError).reason?.[0]}
          onConfirm={confirmAction}
          onCancel={closeAction}
        />
      )}
    </div>
  )
}

export function UserDetailPage() {
  const id = parseId(useParams().userId ?? null)
  if (!id) {
    return <NotFound title="User not found" backTo="/admin/users" backLabel="Back to users" />
  }
  return <UserDetail key={id} userId={id} />
}
