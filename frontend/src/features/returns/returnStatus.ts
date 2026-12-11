import type { BadgeTone, ReturnReason, ReturnStatus } from '../../types'

export const RETURN_STATUSES: ReturnStatus[] = [
  'REQUESTED',
  'SELLER_ACCEPTED',
  'SELLER_REJECTED',
  'APPROVED',
  'COMPLETED',
  'REJECTED',
  'CANCELLED',
]

export const RETURN_STATUS_LABELS: Record<ReturnStatus, string> = {
  REQUESTED: 'Requested',
  SELLER_ACCEPTED: 'Accepted by seller',
  SELLER_REJECTED: 'Disputed by seller',
  APPROVED: 'Approved',
  REJECTED: 'Not approved',
  COMPLETED: 'Completed',
  CANCELLED: 'Cancelled',
}

export const RETURN_STATUS_TONES: Record<ReturnStatus, BadgeTone> = {
  REQUESTED: 'warning',
  SELLER_ACCEPTED: 'info',
  SELLER_REJECTED: 'warning',
  APPROVED: 'info',
  REJECTED: 'error',
  COMPLETED: 'success',
  CANCELLED: 'neutral',
}

export const RETURN_REASON_LABELS: Record<ReturnReason, string> = {
  DAMAGED: 'Damaged or faulty',
  WRONG_ITEM: 'Wrong item received',
  NOT_AS_DESCRIBED: 'Not as described',
  NO_LONGER_NEEDED: 'No longer needed',
  OTHER: 'Other',
}

export const RETURN_REASONS = Object.keys(RETURN_REASON_LABELS) as ReturnReason[]
export const RETURN_DETAILS_MAX_LENGTH = 1000
export const RETURN_NOTE_MAX_LENGTH = 500
