import type { ProductOrdering } from '../../types'

export const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/

export interface PriceErrors {
  min?: string
  max?: string
}

export function priceErrors(min: string, max: string): PriceErrors {
  const validMin = min && PRICE_PATTERN.test(min) ? min : undefined
  const validMax = max && PRICE_PATTERN.test(max) ? max : undefined
  return {
    min: min && !validMin ? 'Enter an amount like 499 or 499.50.' : undefined,
    max:
      max && !validMax
        ? 'Enter an amount like 999 or 999.50.'
        : validMin !== undefined && validMax !== undefined && Number(validMin) > Number(validMax)
          ? 'Max price must be at least the min price.'
          : undefined,
  }
}

export const ORDERING_OPTIONS: { value: ProductOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'name', label: 'Name A–Z' },
  { value: '-name', label: 'Name Z–A' },
  { value: 'price', label: 'Price: low to high' },
  { value: '-price', label: 'Price: high to low' },
]
