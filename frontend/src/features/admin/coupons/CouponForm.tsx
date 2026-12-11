import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { listAllCategories } from '../../../services/adminCategoryService'
import { createCoupon, updateCoupon, type CouponResult } from '../../../services/adminCouponService'
import { listProducts } from '../../../services/adminProductService'
import { listShops } from '../../../services/adminShopService'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import type { Coupon, CouponDiscountType, FieldErrors } from '../../../types'
import { categoryPathLabel } from '../../../utils/categoryTree'
import { toCouponInput, validateCoupon, valuesFrom, type CouponFormValues } from './couponValues'
import { ScopePicker } from './ScopePicker'

const SEARCH_LIMIT = 10

const searchProducts = async (text: string) =>
  (await listProducts({ search: text || undefined, pageSize: SEARCH_LIMIT })).results

const searchShops = async (text: string) =>
  (await listShops({ search: text || undefined, pageSize: SEARCH_LIMIT })).results

const searchCategories = async (text: string) =>
  (await listAllCategories())
    .map((category) => ({ id: category.id, name: categoryPathLabel(category) }))
    .filter((category) => category.name.toLowerCase().includes(text.toLowerCase()))

interface CouponFormProps {
  coupon: Coupon | null
  onSaved: (result: CouponResult) => void
}

export function CouponForm({ coupon, onSaved }: CouponFormProps) {
  const [values, setValues] = useState(() => valuesFrom(coupon))
  const [errors, setErrors] = useState<FieldErrors>({})
  const [failure, setFailure] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const update = (changes: Partial<CouponFormValues>) => setValues((current) => ({ ...current, ...changes }))
  const isPercentage = values.discountType === 'PERCENTAGE'

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const found = validateCoupon(values, coupon === null)
    setErrors(found)
    setFailure(null)
    if (Object.keys(found).length > 0) {
      return
    }
    setSaving(true)
    try {
      const input = toCouponInput(values, coupon)
      onSaved(coupon ? await updateCoupon(coupon.id, input) : await createCoupon(input))
    } catch (error) {
      setErrors(fieldErrorsOf(error))
      setFailure(errorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card form-card" aria-label="Coupon" onSubmit={handleSubmit} noValidate>
      <div className="form-grid">
        <Input
          label="Code"
          value={values.code}
          maxLength={32}
          disabled={coupon !== null}
          onChange={(event) => update({ code: event.target.value })}
          error={errors.code?.[0]}
          helperText={coupon ? "The code can't be changed." : 'Customers type this at checkout, like SAVE10.'}
          required
        />
        <Input
          label="Description"
          value={values.description}
          maxLength={255}
          onChange={(event) => update({ description: event.target.value })}
          error={errors.description?.[0]}
          helperText="Optional. Only admins see it."
        />
      </div>

      <h2 className="form-section-title">Discount</h2>
      <div className="form-grid form-grid-compact">
        <Select
          label="Discount type"
          value={values.discountType}
          onChange={(event) => update({ discountType: event.target.value as CouponDiscountType })}
          error={errors.discount_type?.[0]}
        >
          <option value="PERCENTAGE">Percentage</option>
          <option value="FIXED">Fixed amount</option>
        </Select>
        <Input
          label={isPercentage ? 'Discount (%)' : 'Discount (₹)'}
          inputMode="decimal"
          value={values.discountValue}
          onChange={(event) => update({ discountValue: event.target.value })}
          error={errors.discount_value?.[0]}
          required
        />
        {isPercentage && (
          <Input
            label="Maximum discount (₹)"
            inputMode="decimal"
            value={values.maximumDiscount}
            onChange={(event) => update({ maximumDiscount: event.target.value })}
            error={errors.maximum_discount?.[0]}
            helperText="Optional."
          />
        )}
        <Input
          label="Minimum order value (₹)"
          inputMode="decimal"
          value={values.minimumOrderAmount}
          onChange={(event) => update({ minimumOrderAmount: event.target.value })}
          error={errors.minimum_order_amount?.[0]}
          helperText="Items total after product discounts. Use 0 for no minimum."
          required
        />
      </div>

      <h2 className="form-section-title">Validity and limits</h2>
      <div className="form-grid">
        <Input
          label="Starts"
          type="datetime-local"
          value={values.startsAt}
          onChange={(event) => update({ startsAt: event.target.value })}
          error={errors.starts_at?.[0]}
          helperText={coupon ? undefined : 'Leave empty to start now.'}
        />
        <Input
          label="Ends"
          type="datetime-local"
          value={values.endsAt}
          onChange={(event) => update({ endsAt: event.target.value })}
          error={errors.ends_at?.[0]}
          helperText="Leave empty for no end."
        />
        <Input
          label="Total uses"
          inputMode="numeric"
          value={values.usageLimit}
          onChange={(event) => update({ usageLimit: event.target.value })}
          error={errors.usage_limit?.[0]}
          helperText="Leave empty for no limit."
        />
        <Input
          label="Uses per customer"
          inputMode="numeric"
          value={values.usageLimitPerCustomer}
          onChange={(event) => update({ usageLimitPerCustomer: event.target.value })}
          error={errors.usage_limit_per_customer?.[0]}
          helperText="Leave empty for no limit."
        />
      </div>

      <h2 className="form-section-title">Eligible items</h2>
      <p className="helper-text">
        Leave these empty to include every product. Otherwise the discount applies to items that match any choice.
      </p>
      <div className="scope-grid">
        <ScopePicker
          label="Products"
          selected={values.products}
          search={searchProducts}
          onChange={(products) => update({ products })}
        />
        <ScopePicker
          label="Categories"
          selected={values.categories}
          search={searchCategories}
          onChange={(categories) => update({ categories })}
        />
        <ScopePicker label="Shops" selected={values.shops} search={searchShops} onChange={(shops) => update({ shops })} />
      </div>

      {failure && (
        <div className="form-field">
          <Alert tone="error">{failure}</Alert>
        </div>
      )}
      <div className="form-actions">
        <Button type="submit" loading={saving}>
          {coupon ? 'Save changes' : 'Create coupon'}
        </Button>
      </div>
    </form>
  )
}
