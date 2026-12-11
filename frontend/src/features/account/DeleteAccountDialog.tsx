import { useState } from 'react'

import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { PageLoader } from '../../components/common/PageLoader'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { PasswordInput } from '../../components/ui/PasswordInput'
import { useAsync } from '../../hooks/useAsync'
import { ApiError, errorMessage, fieldErrorsOf } from '../../services/api'
import { deleteAccount, getAccountDeletionEligibility } from '../../services/authService'
import type { AccountDeletionBlocker, Role } from '../../types'

const CONFIRMATION_WORD = 'DELETE'
const REASON_MAX_LENGTH = 1000
const CONFLICT_STATUS = 409
const SHOP_SUSPENDED = 'SHOP_SUSPENDED'

const CUSTOMER_CONSEQUENCES = [
  "You'll be signed out and can't sign in again.",
  'Your name, email, phone, saved addresses, cart and wishlist are removed.',
  'Past orders are kept for our records, including their delivery address. Your published reviews stay, shown as "Deleted user".',
]

const SELLER_CONSEQUENCES = [
  "You'll be signed out and can't sign in again.",
  'Your shop closes and all its products are taken off sale.',
  'Your name, email and phone are removed from your account.',
  'Past orders, payments and shop details are kept for our records.',
]

interface DeleteAccountDialogProps {
  role: Role
  onDeleted: (message: string) => void
  onClose: () => void
}

interface DeletionErrors {
  password?: string
  confirmation?: string
}

function describeBlocker({ code, message, count }: AccountDeletionBlocker): string {
  return code === SHOP_SUSPENDED ? message : `${message} ${count} remaining.`
}

export function DeleteAccountDialog({ role, onDeleted, onClose }: DeleteAccountDialogProps) {
  const { data, error, loading, reload } = useAsync(getAccountDeletionEligibility)
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [errors, setErrors] = useState<DeletionErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleConfirm = async (reason: string) => {
    if (submitting) {
      return
    }
    const validationErrors: DeletionErrors = {
      password: password ? undefined : 'Enter your password.',
      confirmation: confirmation === CONFIRMATION_WORD ? undefined : `Type ${CONFIRMATION_WORD} in capital letters.`,
    }
    setErrors(validationErrors)
    setFormError(null)
    if (validationErrors.password || validationErrors.confirmation) {
      return
    }
    setSubmitting(true)
    try {
      onDeleted(await deleteAccount({ password, confirmation, reason }))
    } catch (failure) {
      const fieldErrors = fieldErrorsOf(failure)
      setErrors({ password: fieldErrors.password?.[0], confirmation: fieldErrors.confirmation?.[0] })
      setFormError(fieldErrors.password || fieldErrors.confirmation ? null : errorMessage(failure))
      setSubmitting(false)
      if (failure instanceof ApiError && failure.status === CONFLICT_STATUS) {
        reload()
      }
    }
  }

  if (data?.can_delete) {
    return (
      <ConfirmDialog
        title="Delete your account?"
        message={
          <div className="stack stack-sm">
            <Alert tone="error">This is permanent and can't be undone.</Alert>
            <ul>
              {(role === 'SELLER' ? SELLER_CONSEQUENCES : CUSTOMER_CONSEQUENCES).map((consequence) => (
                <li key={consequence}>{consequence}</li>
              ))}
            </ul>
            <PasswordInput
              label="Password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value)
                setErrors((current) => ({ ...current, password: undefined }))
              }}
              error={errors.password}
              autoComplete="current-password"
              maxLength={128}
              required
            />
            <Input
              label={`Type ${CONFIRMATION_WORD} to confirm`}
              value={confirmation}
              onChange={(event) => {
                setConfirmation(event.target.value)
                setErrors((current) => ({ ...current, confirmation: undefined }))
              }}
              error={errors.confirmation}
              autoComplete="off"
              maxLength={20}
              required
            />
          </div>
        }
        confirmLabel="Delete account"
        confirmVariant="danger"
        dismissLabel="Keep account"
        reasonField={{ label: 'Reason (optional)', maxLength: REASON_MAX_LENGTH, optional: true }}
        submitting={submitting}
        error={formError}
        onConfirm={handleConfirm}
        onCancel={onClose}
      />
    )
  }

  return (
    <Modal
      title={data ? "Your account can't be deleted yet" : 'Delete account'}
      onClose={onClose}
      footer={
        <Button variant="secondary" onClick={onClose}>
          Close
        </Button>
      }
    >
      {loading && <PageLoader label="Checking your account" />}
      {error && (
        <Alert
          tone="error"
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      )}
      {data && (
        <div className="stack stack-sm">
          <p>Once these are finished, you can come back and delete your account:</p>
          <ul>
            {data.blockers.map((blocker) => (
              <li key={blocker.code}>{describeBlocker(blocker)}</li>
            ))}
          </ul>
        </div>
      )}
    </Modal>
  )
}
