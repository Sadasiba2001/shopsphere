import { APP_NAME } from '../../config/brand'
import type { BadgeTone, OrderHistoryEntry, OrderStatus, Role } from '../../types'

export const ORDER_STATUSES: OrderStatus[] = ['PENDING', 'CONFIRMED', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CANCELLED']

export const ORDER_STATUS_LABELS: Record<OrderStatus, string> = {
  PENDING: 'Pending',
  CONFIRMED: 'Confirmed',
  PROCESSING: 'Processing',
  SHIPPED: 'Shipped',
  DELIVERED: 'Delivered',
  CANCELLED: 'Cancelled',
}

export const ORDER_STATUS_TONES: Record<OrderStatus, BadgeTone> = {
  PENDING: 'warning',
  CONFIRMED: 'info',
  PROCESSING: 'info',
  SHIPPED: 'info',
  DELIVERED: 'success',
  CANCELLED: 'error',
}

export const CANCEL_REASON_MAX_LENGTH = 255

const ACTOR_LABELS: Record<Role, string> = {
  CUSTOMER: 'the customer',
  SELLER: 'the seller',
  ADMIN: APP_NAME,
}

export function cancellationNote(history: OrderHistoryEntry[], itemId: number): string | null {
  const entry = history.find((change) => change.order_item_id === itemId && change.new_status === 'CANCELLED')
  if (!entry) {
    return null
  }
  const actor = entry.changed_by_role ? ` by ${ACTOR_LABELS[entry.changed_by_role]}` : ''
  return `Cancelled${actor}${entry.reason ? `: ${entry.reason}` : '.'}`
}
