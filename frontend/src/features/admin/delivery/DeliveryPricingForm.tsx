import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { saveDeliveryPricing } from '../../../services/adminDeliveryService'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import type { DeliveryPricing, FieldErrors } from '../../../types'
import { isAmount, isPositiveAmount } from '../../../utils/money'

interface DeliveryPricingFormProps {
  current?: DeliveryPricing
  onSaved: (message: string) => void
}

function validate(charge: string, minimum: string): FieldErrors {
  const errors: FieldErrors = {}
  if (!isAmount(charge)) {
    errors.charge = ['Enter 0 or more, with up to 2 decimal places.']
  }
  if (minimum && !isPositiveAmount(minimum)) {
    errors.free_delivery_minimum = ['Enter an amount above 0, or leave it empty.']
  }
  return errors
}

export function DeliveryPricingForm({ current, onSaved }: DeliveryPricingFormProps) {
  const [charge, setCharge] = useState(current?.charge ?? '0')
  const [minimum, setMinimum] = useState(current?.free_delivery_minimum ?? '')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const input = { charge: charge.trim(), minimum: minimum.trim() }
    const found = validate(input.charge, input.minimum)
    setErrors(found)
    setFailure(null)
    if (Object.keys(found).length > 0) {
      return
    }
    setSaving(true)
    try {
      const result = await saveDeliveryPricing({
        charge: input.charge,
        free_delivery_minimum: input.minimum || null,
      })
      onSaved(result.message)
    } catch (saveFailure) {
      setErrors(fieldErrorsOf(saveFailure))
      setFailure(errorMessage(saveFailure))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card form-card" aria-label="Delivery pricing" onSubmit={handleSubmit} noValidate>
      <div className="form-grid">
        <Input
          label="Delivery charge per order (₹)"
          inputMode="decimal"
          value={charge}
          onChange={(event) => setCharge(event.target.value)}
          error={errors.charge?.[0]}
          helperText="Use 0 for free delivery on every order."
          required
        />
        <Input
          label="Free delivery from (₹)"
          inputMode="decimal"
          value={minimum}
          onChange={(event) => setMinimum(event.target.value)}
          error={errors.free_delivery_minimum?.[0]}
          helperText="Optional. Compared with the items total after product discounts, before any coupon."
        />
      </div>
      {failure && (
        <div className="form-field">
          <Alert tone="error">{failure}</Alert>
        </div>
      )}
      <div className="form-actions">
        <Button type="submit" loading={saving}>
          Save pricing
        </Button>
      </div>
    </form>
  )
}
