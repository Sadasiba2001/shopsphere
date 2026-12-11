import type { FilterErrors, FilterValues } from '../../components/common/FilterMenu'
import type { BadgeTone, MovementType } from '../../types'

export const MOVEMENT_TYPES: MovementType[] = [
  'STOCK_IN',
  'STOCK_OUT',
  'ADJUSTMENT',
  'ORDER_DEDUCTION',
  'ORDER_RESTORATION',
]

export const MOVEMENT_TYPE_LABELS: Record<MovementType, string> = {
  STOCK_IN: 'Stock in',
  STOCK_OUT: 'Stock out',
  ADJUSTMENT: 'Adjustment',
  ORDER_DEDUCTION: 'Order deduction',
  ORDER_RESTORATION: 'Order restoration',
}

export const MOVEMENT_TYPE_TONES: Record<MovementType, BadgeTone> = {
  STOCK_IN: 'success',
  STOCK_OUT: 'warning',
  ADJUSTMENT: 'info',
  ORDER_DEDUCTION: 'neutral',
  ORDER_RESTORATION: 'neutral',
}

export const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/

export function movementDateRange(dateFrom: string | undefined, dateTo: string | undefined) {
  const invalid = dateFrom !== undefined && dateTo !== undefined && dateFrom > dateTo
  return {
    dateFrom,
    dateTo: invalid ? undefined : dateTo,
  }
}

export function movementDateErrors({ date_from: dateFrom, date_to: dateTo }: FilterValues): FilterErrors {
  return {
    date_to: dateFrom && dateTo && dateFrom > dateTo ? 'The end date must be on or after the start date.' : undefined,
  }
}
