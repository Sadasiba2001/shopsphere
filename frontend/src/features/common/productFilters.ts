import type { FilterErrors, FilterValues } from '../../components/common/FilterMenu'
import type { ProductOrdering } from '../../types'

export const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/

export const PRODUCT_FILTER_KEYS = ['search', 'category', 'brand', 'is_active', 'in_stock', 'min_price', 'max_price']

export function priceErrors({ min_price: min = '', max_price: max = '' }: FilterValues): FilterErrors {
  const validMin = PRICE_PATTERN.test(min)
  const validMax = PRICE_PATTERN.test(max)
  const rangeInvalid = validMin && validMax && Number(min) > Number(max)
  return {
    min_price: min && !validMin ? 'Enter an amount like 499 or 499.50.' : undefined,
    max_price:
      max && !validMax
        ? 'Enter an amount like 999 or 999.50.'
        : rangeInvalid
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
