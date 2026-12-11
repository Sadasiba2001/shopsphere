import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { adjustStock, type StockAdjustmentResult } from '../../../services/adminInventoryService'
import type { AdminInventory } from '../../../types'
import { withOption } from '../../../utils/productOptions'

const MAX_STOCK_QUANTITY = 1_000_000
const REASON_MAX_LENGTH = 255
const FORM_ID = 'adjust-stock-form'

interface AdjustErrors {
  new_quantity?: string
  reason?: string
}

interface AdjustStockDialogProps {
  inventory: AdminInventory
  onAdjusted: (result: StockAdjustmentResult) => void
  onClose: () => void
}

export function AdjustStockDialog({ inventory, onAdjusted, onClose }: AdjustStockDialogProps) {
  const [quantity, setQuantity] = useState(String(inventory.available_quantity))
  const [reason, setReason] = useState('')
  const [errors, setErrors] = useState<AdjustErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const parsedQuantity = Number(quantity)
  const quantityValid = /^\d+$/.test(quantity.trim()) && parsedQuantity <= MAX_STOCK_QUANTITY
  const difference = quantityValid ? parsedQuantity - inventory.available_quantity : 0

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors: AdjustErrors = {}
    if (!quantity.trim()) {
      validationErrors.new_quantity = 'Enter the new stock quantity.'
    } else if (!quantityValid) {
      validationErrors.new_quantity = `Enter a whole number from 0 to ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`
    } else if (parsedQuantity === inventory.available_quantity) {
      validationErrors.new_quantity = 'Enter a quantity different from the current stock.'
    }
    if (!reason.trim()) {
      validationErrors.reason = 'Enter a reason for the adjustment.'
    } else if (reason.trim().length > REASON_MAX_LENGTH) {
      validationErrors.reason = `Keep the reason under ${REASON_MAX_LENGTH} characters.`
    }
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSaving(true)
    try {
      const result = await adjustStock(inventory, { new_quantity: parsedQuantity, reason: reason.trim() })
      onAdjusted(result)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({ new_quantity: fieldErrors.new_quantity?.[0], reason: fieldErrors.reason?.[0] })
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <Modal
      title="Adjust stock"
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            Save adjustment
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <p className="form-field">
          Set the exact stock count for <strong>{withOption(inventory.product.name, inventory.variant)}</strong>. Current stock is{' '}
          <strong>{inventory.available_quantity}</strong>. The change is recorded in the stock history.
        </p>
        <Input
          label="New quantity"
          fieldWidth="short"
          type="number"
          inputMode="numeric"
          min={0}
          max={MAX_STOCK_QUANTITY}
          step={1}
          value={quantity}
          onChange={(event) => {
            setQuantity(event.target.value)
            setErrors((current) => ({ ...current, new_quantity: undefined }))
          }}
          error={errors.new_quantity}
          helperText={
            difference !== 0 ? `${difference > 0 ? '+' : ''}${difference} compared with current stock` : undefined
          }
          autoFocus
          required
        />
        <TextArea
          label="Reason"
          rows={2}
          value={reason}
          maxLength={REASON_MAX_LENGTH}
          placeholder="For example: stock count correction after audit"
          onChange={(event) => {
            setReason(event.target.value)
            setErrors((current) => ({ ...current, reason: undefined }))
          }}
          error={errors.reason}
          helperText={`${reason.length}/${REASON_MAX_LENGTH} characters`}
          required
        />
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
