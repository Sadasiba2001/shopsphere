import { useId, useState, type FormEvent } from 'react'

import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { Select, TextArea } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../services/api'
import { requestReturn, type ReturnResult } from '../../services/returnService'
import type { FieldErrors, OrderItem, ReturnReason } from '../../types'
import { formatCurrency } from '../../utils/formatCurrency'
import { orderItemName } from '../../utils/productOptions'
import { RETURN_DETAILS_MAX_LENGTH, RETURN_REASON_LABELS, RETURN_REASONS } from './returnStatus'

interface ReturnRequestDialogProps {
  item: OrderItem
  onRequested: (result: ReturnResult) => void
  onClose: () => void
}

export function ReturnRequestDialog({ item, onRequested, onClose }: ReturnRequestDialogProps) {
  const formId = useId()
  const [reason, setReason] = useState<ReturnReason | ''>('')
  const [details, setDetails] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFailure(null)
    if (!reason) {
      setErrors({ reason: ['Choose a reason.'] })
      return
    }
    if (reason === 'OTHER' && !details.trim()) {
      setErrors({ details: ['Tell us why you want to return this item.'] })
      return
    }
    setErrors({})
    setSubmitting(true)
    try {
      onRequested(await requestReturn(item.id, reason, details.trim()))
    } catch (error) {
      setErrors(fieldErrorsOf(error))
      setFailure(errorMessage(error))
      setSubmitting(false)
    }
  }

  return (
    <Modal
      title="Return item"
      onClose={onClose}
      closeDisabled={submitting}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Keep item
          </Button>
          <Button type="submit" form={formId} loading={submitting}>
            Request return
          </Button>
        </>
      }
    >
      <form id={formId} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <p>
          Return {item.quantity} × {orderItemName(item)}. If it's approved and received, we refund{' '}
          {formatCurrency(Number(item.item_total) - Number(item.coupon_discount))}. Delivery charges aren't refunded.
        </p>
        <Select
          label="Reason"
          value={reason}
          onChange={(event) => setReason(event.target.value as ReturnReason | '')}
          error={errors.reason?.[0]}
          required
        >
          <option value="">Choose a reason</option>
          {RETURN_REASONS.map((option) => (
            <option key={option} value={option}>
              {RETURN_REASON_LABELS[option]}
            </option>
          ))}
        </Select>
        <TextArea
          label={reason === 'OTHER' ? 'Details' : 'Details (optional)'}
          rows={3}
          value={details}
          maxLength={RETURN_DETAILS_MAX_LENGTH}
          onChange={(event) => setDetails(event.target.value)}
          error={errors.details?.[0]}
          helperText="The seller and our team will see this."
        />
        {failure && <Alert tone="error">{failure}</Alert>}
      </form>
    </Modal>
  )
}
