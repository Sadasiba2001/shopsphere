import type { Coupon, CouponDiscountType, CouponInput, FieldErrors, NamedRecord } from '../../../types'
import { isAmount, isPositiveAmount } from '../../../utils/money'

const CODE_PATTERN = /^[A-Z0-9][A-Z0-9_-]{2,31}$/
const COUNT_PATTERN = /^[1-9]\d*$/

export interface CouponFormValues {
  code: string
  description: string
  discountType: CouponDiscountType
  discountValue: string
  maximumDiscount: string
  minimumOrderAmount: string
  startsAt: string
  endsAt: string
  usageLimit: string
  usageLimitPerCustomer: string
  products: NamedRecord[]
  categories: NamedRecord[]
  shops: NamedRecord[]
}

function toLocalInput(value: string | null | undefined): string {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

export function valuesFrom(coupon: Coupon | null): CouponFormValues {
  return {
    code: coupon?.code ?? '',
    description: coupon?.description ?? '',
    discountType: coupon?.discount_type ?? 'PERCENTAGE',
    discountValue: coupon?.discount_value ?? '',
    maximumDiscount: coupon?.maximum_discount ?? '',
    minimumOrderAmount: coupon?.minimum_order_amount ?? '0',
    startsAt: toLocalInput(coupon?.starts_at),
    endsAt: toLocalInput(coupon?.ends_at),
    usageLimit: coupon?.usage_limit?.toString() ?? '',
    usageLimitPerCustomer: coupon ? (coupon.usage_limit_per_customer?.toString() ?? '') : '1',
    products: coupon?.products ?? [],
    categories: coupon?.categories ?? [],
    shops: coupon?.shops ?? [],
  }
}

export function validateCoupon(values: CouponFormValues, isNew: boolean): FieldErrors {
  const errors: FieldErrors = {}
  if (isNew && !CODE_PATTERN.test(values.code.trim().toUpperCase())) {
    errors.code = ['Use 3 to 32 letters, digits, hyphens or underscores.']
  }
  if (!isPositiveAmount(values.discountValue)) {
    errors.discount_value = ['Enter an amount above 0, with up to 2 decimal places.']
  } else if (values.discountType === 'PERCENTAGE' && Number(values.discountValue) > 100) {
    errors.discount_value = ['Enter a percentage up to 100.']
  }
  if (values.discountType === 'PERCENTAGE' && values.maximumDiscount && !isPositiveAmount(values.maximumDiscount)) {
    errors.maximum_discount = ['Enter an amount above 0, or leave it empty.']
  }
  if (!isAmount(values.minimumOrderAmount)) {
    errors.minimum_order_amount = ['Enter 0 or more, with up to 2 decimal places.']
  }
  if (values.usageLimit && !COUNT_PATTERN.test(values.usageLimit)) {
    errors.usage_limit = ['Enter a whole number above 0, or leave it empty.']
  }
  if (values.usageLimitPerCustomer && !COUNT_PATTERN.test(values.usageLimitPerCustomer)) {
    errors.usage_limit_per_customer = ['Enter a whole number above 0, or leave it empty.']
  }
  if (values.startsAt && values.endsAt && values.endsAt <= values.startsAt) {
    errors.ends_at = ['Choose an end after the start.']
  }
  return errors
}

function toDateTime(value: string, saved: string | null | undefined): string {
  return saved && value === toLocalInput(saved) ? saved : new Date(value).toISOString()
}

export function toCouponInput(values: CouponFormValues, coupon: Coupon | null): CouponInput {
  return {
    ...(coupon ? {} : { code: values.code.trim().toUpperCase() }),
    description: values.description.trim(),
    discount_type: values.discountType,
    discount_value: values.discountValue,
    maximum_discount: values.discountType === 'PERCENTAGE' ? values.maximumDiscount || null : null,
    minimum_order_amount: values.minimumOrderAmount,
    ...(values.startsAt ? { starts_at: toDateTime(values.startsAt, coupon?.starts_at) } : {}),
    ends_at: values.endsAt ? toDateTime(values.endsAt, coupon?.ends_at) : null,
    usage_limit: values.usageLimit ? Number(values.usageLimit) : null,
    usage_limit_per_customer: values.usageLimitPerCustomer ? Number(values.usageLimitPerCustomer) : null,
    products: values.products.map((product) => product.id),
    categories: values.categories.map((category) => category.id),
    shops: values.shops.map((shop) => shop.id),
  }
}
