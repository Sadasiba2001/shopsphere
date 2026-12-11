import type { BadgeTone, Coupon, CouponState } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'

export const COUPON_STATE_LABELS: Record<CouponState, string> = {
  ACTIVE: 'Active',
  INACTIVE: 'Inactive',
  SCHEDULED: 'Scheduled',
  EXPIRED: 'Expired',
  USED_UP: 'Used up',
}

export const COUPON_STATE_TONES: Record<CouponState, BadgeTone> = {
  ACTIVE: 'success',
  INACTIVE: 'neutral',
  SCHEDULED: 'info',
  EXPIRED: 'warning',
  USED_UP: 'warning',
}

export function describeDiscount(coupon: Coupon): string {
  if (coupon.discount_type === 'FIXED') {
    return formatCurrency(coupon.discount_value)
  }
  const percentage = `${Number(coupon.discount_value)}%`
  return coupon.maximum_discount ? `${percentage}, up to ${formatCurrency(coupon.maximum_discount)}` : percentage
}

export function describeUsage(coupon: Coupon): string {
  return coupon.usage_limit ? `${coupon.times_used} of ${coupon.usage_limit}` : String(coupon.times_used)
}
