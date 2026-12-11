import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import {
  adjustMyStock,
  stockIn,
  stockOut,
  type StockChangeResult,
} from '../../../services/sellerInventoryService'
import type { Inventory } from '../../../types'
import { withOption } from '../../../utils/productOptions'

export type StockChangeMode = 'in' | 'out' | 'adjust'

const MAX_STOCK_QUANTITY = 1_000_000
const REASON_MAX_LENGTH = 255
const REFERENCE_MAX_LENGTH = 64
const FORM_ID = 'stock-change-form'

const MODES: { value: StockChangeMode; label: string }[] = [
  { value: 'in', label: 'Add stock' },
  { value: 'out', label: 'Remove stock' },
  { value: 'adjust', label: 'Set exact count' },
]

interface StockErrors {
  quantity?: string
  reason?: string
  reference?: string
}

interface StockChangeDialogProps {
  inventory: Inventory
  initialMode?: StockChangeMode
  onChanged: (result: StockChangeResult) => void
  onClose: () => void
}

export function StockChangeDialog({ inventory, initialMode = 'in', onChanged, onClose }: StockChangeDialogProps) {
  const [mode, setMode] = useState<StockChangeMode>(initialMode)
  const [quantity, setQuantity] = useState(initialMode === 'adjust' ? String(inventory.available_quantity) : '')
  const [reason, setReason] = useState('')
  const [reference, setReference] = useState('')
  const [errors, setErrors] = useState<StockErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const current = inventory.available_quantity
  const parsed = Number(quantity)
  const quantityValid = /^\d+$/.test(quantity.trim()) && parsed <= MAX_STOCK_QUANTITY
  const preview =
    quantityValid && quantity.trim()
      ? mode === 'in'
        ? current + parsed
        : mode === 'out'
          ? current - parsed
          : parsed
      : null

  const changeMode = (nextMode: StockChangeMode) => {
    setMode(nextMode)
    setQuantity(nextMode === 'adjust' ? String(current) : '')
    setErrors({})
    setFormError(null)
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors: StockErrors = {}
    if (!quantity.trim()) {
      validationErrors.quantity = mode === 'adjust' ? 'Enter the new stock count.' : 'Enter a quantity.'
    } else if (!quantityValid) {
      validationErrors.quantity = `Enter a whole number up to ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`
    } else if (mode !== 'adjust' && parsed < 1) {
      validationErrors.quantity = 'Enter at least 1.'
    } else if (mode === 'out' && parsed > current) {
      validationErrors.quantity = `You only have ${current} in stock.`
    } else if (mode === 'in' && current + parsed > MAX_STOCK_QUANTITY) {
      validationErrors.quantity = `Stock can't go above ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`
    } else if (mode === 'adjust' && parsed === current) {
      validationErrors.quantity = 'Enter a count different from the current stock.'
    }
    if (mode !== 'in' && !reason.trim()) {
      validationErrors.reason = 'Enter a reason.'
    }
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSaving(true)
    try {
      const result =
        mode === 'in'
          ? await stockIn(inventory, { quantity: parsed, reason: reason.trim(), reference: reference.trim() })
          : mode === 'out'
            ? await stockOut(inventory, { quantity: parsed, reason: reason.trim(), reference: reference.trim() })
            : await adjustMyStock(inventory, { new_quantity: parsed, reason: reason.trim() })
      onChanged(result)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({
        quantity: (fieldErrors.quantity ?? fieldErrors.new_quantity)?.[0],
        reason: fieldErrors.reason?.[0],
        reference: fieldErrors.reference?.[0],
      })
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <Modal
      title="Update stock"
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            {MODES.find((option) => option.value === mode)?.label}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <p className="form-field">
          <strong>{withOption(inventory.product.name, inventory.variant)}</strong> has <strong>{current}</strong> in stock.
        </p>
        <div className="tabs page-tabs" role="tablist" aria-label="Type of stock change">
          {MODES.map((option) => (
            <button
              key={option.value}
              type="button"
              role="tab"
              className="tab"
              aria-selected={mode === option.value}
              onClick={() => changeMode(option.value)}
              disabled={saving}
            >
              {option.label}
            </button>
          ))}
        </div>
        <Input
          fieldWidth="short"
          label={mode === 'adjust' ? 'New stock count' : mode === 'in' ? 'Quantity to add' : 'Quantity to remove'}
          type="number"
          inputMode="numeric"
          min={mode === 'adjust' ? 0 : 1}
          max={MAX_STOCK_QUANTITY}
          step={1}
          value={quantity}
          onChange={(event) => {
            setQuantity(event.target.value)
            setErrors((currentErrors) => ({ ...currentErrors, quantity: undefined }))
          }}
          error={errors.quantity}
          helperText={preview !== null && preview >= 0 ? `Stock after this change: ${preview}` : undefined}
          autoFocus
          required
        />
        <TextArea
          label={mode === 'in' ? 'Reason (optional)' : 'Reason'}
          rows={2}
          value={reason}
          maxLength={REASON_MAX_LENGTH}
          placeholder={
            mode === 'in'
              ? 'For example: new delivery from supplier'
              : mode === 'out'
                ? 'For example: damaged items'
                : 'For example: count correction after stock check'
          }
          onChange={(event) => {
            setReason(event.target.value)
            setErrors((currentErrors) => ({ ...currentErrors, reason: undefined }))
          }}
          error={errors.reason}
          required={mode !== 'in'}
        />
        {mode !== 'adjust' && (
          <Input
            label="Reference (optional)"
            value={reference}
            maxLength={REFERENCE_MAX_LENGTH}
            placeholder="Invoice or delivery number"
            onChange={(event) => {
              setReference(event.target.value)
              setErrors((currentErrors) => ({ ...currentErrors, reference: undefined }))
            }}
            error={errors.reference}
          />
        )}
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
