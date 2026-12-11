import { useState, type FormEvent, type ReactNode } from 'react'

import { Alert } from '../ui/Alert'
import { Button, type ButtonVariant } from '../ui/Button'
import { TextArea } from '../ui/Input'
import { Modal } from '../ui/Modal'

interface ReasonField {
  label: string
  placeholder?: string
  maxLength: number
  optional?: boolean
  requiredMessage?: string
}

interface ConfirmDialogProps {
  title: string
  message: ReactNode
  confirmLabel: string
  confirmVariant?: ButtonVariant
  dismissLabel?: string
  reasonField?: ReasonField
  submitting?: boolean
  error?: string | null
  reasonError?: string
  onConfirm: (reason: string) => void
  onCancel: () => void
}

export function ConfirmDialog({
  title,
  message,
  confirmLabel,
  confirmVariant = 'primary',
  dismissLabel = 'Cancel',
  reasonField,
  submitting = false,
  error,
  reasonError,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const [reason, setReason] = useState('')
  const [localReasonError, setLocalReasonError] = useState<string | undefined>()

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmedReason = reason.trim()
    if (reasonField && !reasonField.optional && !trimmedReason) {
      setLocalReasonError(reasonField.requiredMessage ?? 'Enter a reason. The seller will see it.')
      return
    }
    if (reasonField && trimmedReason.length > reasonField.maxLength) {
      setLocalReasonError(`Keep the reason under ${reasonField.maxLength} characters.`)
      return
    }
    setLocalReasonError(undefined)
    onConfirm(trimmedReason)
  }

  const formId = `confirm-${title.replace(/\s+/g, '-').toLowerCase()}`

  return (
    <Modal
      title={title}
      onClose={onCancel}
      closeDisabled={submitting}
      footer={
        <>
          <Button variant="secondary" onClick={onCancel} disabled={submitting}>
            {dismissLabel}
          </Button>
          <Button type="submit" form={formId} variant={confirmVariant} loading={submitting}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      <form id={formId} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <div>{message}</div>
        {reasonField && (
          <TextArea
            label={reasonField.label}
            placeholder={reasonField.placeholder}
            rows={4}
            value={reason}
            maxLength={reasonField.maxLength}
            onChange={(event) => {
              setReason(event.target.value)
              setLocalReasonError(undefined)
            }}
            error={localReasonError ?? reasonError}
            helperText={`${reason.length}/${reasonField.maxLength} characters`}
            required={!reasonField.optional}
          />
        )}
        {error && <Alert tone="error">{error}</Alert>}
      </form>
    </Modal>
  )
}
