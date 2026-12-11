import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { updateLowStockThreshold } from '../../../services/sellerInventoryService'
import type { Inventory } from '../../../types'

const MAX_STOCK_QUANTITY = 1_000_000
const FORM_ID = 'threshold-form'

interface ThresholdDialogProps {
  inventory: Inventory
  onSaved: (result: { inventory: Inventory; message: string }) => void
  onClose: () => void
}

export function ThresholdDialog({ inventory, onSaved, onClose }: ThresholdDialogProps) {
  const [value, setValue] = useState(String(inventory.low_stock_threshold))
  const [error, setError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmed = value.trim()
    if (!/^\d+$/.test(trimmed) || Number(trimmed) > MAX_STOCK_QUANTITY) {
      setError(`Enter a whole number from 0 to ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`)
      return
    }
    if (Number(trimmed) === inventory.low_stock_threshold) {
      onClose()
      return
    }
    setError(undefined)
    setFormError(null)
    setSaving(true)
    try {
      onSaved(await updateLowStockThreshold(inventory.product.id, Number(trimmed)))
    } catch (saveError) {
      setError(fieldErrorsOf(saveError).low_stock_threshold?.[0])
      setFormError(errorMessage(saveError))
      setSaving(false)
    }
  }

  return (
    <Modal
      title="Low-stock alert"
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            Save alert level
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <Input
          label="Alert me when stock is at or below"
          fieldWidth="short"
          type="number"
          inputMode="numeric"
          min={0}
          max={MAX_STOCK_QUANTITY}
          step={1}
          value={value}
          onChange={(event) => {
            setValue(event.target.value)
            setError(undefined)
          }}
          error={error}
          helperText="The product appears in Low stock when it reaches this level. Use 0 to flag only when it runs out."
          autoFocus
          required
        />
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
