import { listProducts } from '../../../services/adminProductService'
import type { ProductOrdering } from '../../../types'

export const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/

export interface PriceErrors {
  min?: string
  max?: string
}

/** Same rules the page has always used for the min/max price filters. */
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

export type ViewMode = 'list' | 'grid'

export const ORDERING_OPTIONS: { value: ProductOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'name', label: 'Name A–Z' },
  { value: '-name', label: 'Name Z–A' },
  { value: 'price', label: 'Price: low to high' },
  { value: '-price', label: 'Price: high to low' },
]

export interface ProductStatsData {
  total: number | null
  active: number | null
  inactive: number | null
  outOfStock: number | null
}

export type StatFilter = 'all' | 'active' | 'inactive' | 'out_of_stock'

/** Store-wide counts (not affected by the filters below them). Each figure is one count-only request. */
export async function loadProductStats(): Promise<ProductStatsData> {
  const results = await Promise.allSettled([
    listProducts({ pageSize: 1 }),
    listProducts({ isActive: true, pageSize: 1 }),
    listProducts({ isActive: false, pageSize: 1 }),
    listProducts({ inStock: false, pageSize: 1 }),
  ])
  const [total, active, inactive, outOfStock] = results.map((result) =>
    result.status === 'fulfilled' ? result.value.count : null,
  )
  return { total, active, inactive, outOfStock }
}
