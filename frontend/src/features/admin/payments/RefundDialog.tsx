import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { createRefund } from '../../../services/adminPaymentService'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import type { AdminPayment, FieldErrors } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { isPositiveAmount } from '../../../utils/money'

const REASON_MAX_LENGTH = 255
const FORM_ID = 'refund-form'

interface RefundDialogProps {
  payment: AdminPayment
  onRefunded: (message: string) => void
  onClose: () => void
}

function validate(amount: string, reason: string, refundable: number): FieldErrors {
  const errors: FieldErrors = {}
  if (!isPositiveAmount(amount)) {
    errors.amount = ['Enter an amount with up to 2 decimal places.']
  } else if (Number(amount) > refundable) {
    errors.amount = [`Enter ${formatCurrency(refundable)} or less.`]
  }
  if (!reason) {
    errors.reason = ['Enter a reason. The customer will see it.']
  }
  return errors
}

export function RefundDialog({ payment, onRefunded, onClose }: RefundDialogProps) {
  const [amount, setAmount] = useState(payment.refundable_amount)
  const [reason, setReason] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const input = { amount: amount.trim(), reason: reason.trim() }
    const found = validate(input.amount, input.reason, Number(payment.refundable_amount))
    setErrors(found)
    setFailure(null)
    if (Object.keys(found).length > 0) {
      return
    }
    setSubmitting(true)
    try {
      const result = await createRefund({ payment_id: payment.id, ...input })
      onRefunded(result.message)
    } catch (refundFailure) {
      setErrors(fieldErrorsOf(refundFailure))
      setFailure(errorMessage(refundFailure))
      setSubmitting(false)
    }
  }

  return (
    <Modal
      title="Refund payment"
      onClose={onClose}
      closeDisabled={submitting}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} variant="danger" loading={submitting}>
            Refund
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <p>Up to {formatCurrency(payment.refundable_amount)} can be refunded to the customer's original payment method.</p>
        <Input
          label="Amount (₹)"
          fieldWidth="short"
          inputMode="decimal"
          value={amount}
          onChange={(event) => setAmount(event.target.value)}
          error={errors.amount?.[0]}
          required
        />
        <TextArea
          label="Reason"
          rows={2}
          value={reason}
          maxLength={REASON_MAX_LENGTH}
          onChange={(event) => setReason(event.target.value)}
          error={errors.reason?.[0]}
          helperText={`${reason.length}/${REASON_MAX_LENGTH} characters`}
          required
        />
        {failure && <Alert tone="error">{failure}</Alert>}
      </form>
    </Modal>
  )
}
