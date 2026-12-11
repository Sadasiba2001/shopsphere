import type { FilterErrors, FilterValues } from '../../components/common/FilterMenu'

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
