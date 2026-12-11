import type { BadgeTone, ShopStatus } from '../../types'

export const SHOP_STATUSES: ShopStatus[] = ['PENDING', 'APPROVED', 'REJECTED', 'SUSPENDED', 'DRAFT', 'CLOSED']

export const SHOP_STATUS_LABELS: Record<ShopStatus, string> = {
  DRAFT: 'Draft',
  PENDING: 'Pending approval',
  APPROVED: 'Approved',
  REJECTED: 'Rejected',
  SUSPENDED: 'Suspended',
  CLOSED: 'Closed',
}

export const SHOP_STATUS_TONES: Record<ShopStatus, BadgeTone> = {
  DRAFT: 'neutral',
  PENDING: 'warning',
  APPROVED: 'success',
  REJECTED: 'error',
  SUSPENDED: 'error',
  CLOSED: 'neutral',
}

export function isShopStatus(value: string | null): value is ShopStatus {
  return value !== null && (SHOP_STATUSES as string[]).includes(value)
}
