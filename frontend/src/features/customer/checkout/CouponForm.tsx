import { useState, type FormEvent } from 'react'

import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { previewCheckout } from '../../../services/checkoutService'
import type { CheckoutPreview } from '../../../types'

interface CouponFormProps {
  addressId: number
  appliedCode: string
  onChanged: (preview: CheckoutPreview) => void
}

export function CouponForm({ addressId, appliedCode, onChanged }: CouponFormProps) {
  const [code, setCode] = useState('')
  const [failure, setFailure] = useState<string | undefined>()
  const [saving, setSaving] = useState(false)

  const changeCoupon = async (nextCode: string) => {
    setSaving(true)
    setFailure(undefined)
    try {
      onChanged(await previewCheckout(addressId, nextCode))
      setCode('')
    } catch (error) {
      setFailure(fieldErrorsOf(error).coupon_code?.[0] ?? errorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const nextCode = code.trim().toUpperCase()
    if (!nextCode) {
      setFailure('Enter a coupon code.')
      return
    }
    changeCoupon(nextCode)
  }

  if (appliedCode) {
    return (
      <div className="coupon-applied">
        <span>
          Coupon <strong>{appliedCode}</strong> applied
        </span>
        <button type="button" className="link-button" disabled={saving} onClick={() => changeCoupon('')}>
          Remove coupon
        </button>
        {failure && (
          <p className="field-error" role="alert">
            {failure}
          </p>
        )}
      </div>
    )
  }

  return (
    <form className="scope-search" aria-label="Coupon" onSubmit={handleSubmit} noValidate>
      <Input
        label="Coupon code"
        value={code}
        maxLength={32}
        autoComplete="off"
        error={failure}
        onChange={(event) => {
          setCode(event.target.value)
          setFailure(undefined)
        }}
      />
      <Button type="submit" variant="secondary" loading={saving}>
        Apply
      </Button>
    </form>
  )
}
