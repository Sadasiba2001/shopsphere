import type {
  AdminInventory,
  AdminStockMovement,
  DateOrdering,
  InventoryOrdering,
  MovementType,
  Paginated,
  StockAdjustment,
} from '../types'
import { apiRequest } from './api'

export interface InventoryListParams {
  search?: string
  category?: number
  shop?: number
  ordering?: InventoryOrdering
  page?: number
  pageSize?: number
}

export interface MovementListParams {
  movementType?: MovementType
  dateFrom?: string
  dateTo?: string
  shop?: number
  product?: number
  reference?: string
  ordering?: DateOrdering
  page?: number
  pageSize?: number
}

export interface StockAdjustmentResult {
  inventory: AdminInventory
  movement: AdminStockMovement
  message: string
}

function inventoryQuery(params: InventoryListParams) {
  return {
    search: params.search,
    category: params.category,
    shop: params.shop,
    ordering: params.ordering,
    page: params.page,
    page_size: params.pageSize,
  }
}

function movementQuery(params: MovementListParams) {
  return {
    movement_type: params.movementType,
    date_from: params.dateFrom,
    date_to: params.dateTo,
    shop: params.shop,
    product: params.product,
    reference: params.reference,
    ordering: params.ordering,
    page: params.page,
    page_size: params.pageSize,
  }
}

export async function listInventory(params: InventoryListParams = {}): Promise<Paginated<AdminInventory>> {
  const response = await apiRequest<Paginated<AdminInventory>>('/inventory/admin/', { query: inventoryQuery(params) })
  return response.data
}

export async function listLowStock(params: InventoryListParams = {}): Promise<Paginated<AdminInventory>> {
  const response = await apiRequest<Paginated<AdminInventory>>('/inventory/admin/low-stock/', {
    query: inventoryQuery(params),
  })
  return response.data
}

function stockPath(productId: number, variantId?: number): string {
  return variantId ? `/inventory/admin/${productId}/variants/${variantId}/` : `/inventory/admin/${productId}/`
}

export async function getInventory(productId: number, variantId?: number): Promise<AdminInventory> {
  const response = await apiRequest<{ inventory: AdminInventory }>(stockPath(productId, variantId))
  return response.data.inventory
}

export async function adjustStock(
  { product, variant }: AdminInventory,
  adjustment: StockAdjustment,
): Promise<StockAdjustmentResult> {
  const response = await apiRequest<{ inventory: AdminInventory; movement: AdminStockMovement }>(
    `${stockPath(product.id, variant.id)}adjust/`,
    { method: 'POST', body: adjustment },
  )
  return { ...response.data, message: response.message }
}

export async function listMovements(params: MovementListParams = {}): Promise<Paginated<AdminStockMovement>> {
  const response = await apiRequest<Paginated<AdminStockMovement>>('/inventory/admin/movements/', {
    query: movementQuery(params),
  })
  return response.data
}

export async function listProductMovements(
  productId: number,
  params: Omit<MovementListParams, 'shop' | 'product' | 'reference'> = {},
  variantId?: number,
): Promise<Paginated<AdminStockMovement>> {
  const response = await apiRequest<Paginated<AdminStockMovement>>(`${stockPath(productId, variantId)}movements/`, {
    query: movementQuery(params),
  })
  return response.data
}
