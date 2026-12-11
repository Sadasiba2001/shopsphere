import { listProducts } from '../../../services/adminProductService'

export type ViewMode = 'list' | 'grid'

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
