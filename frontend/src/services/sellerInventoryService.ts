import type {
  DateOrdering,
  Inventory,
  InventoryOrdering,
  MovementType,
  Paginated,
  StockAdjustment,
  StockIn,
  StockMovement,
  StockOut,
} from '../types'
import { apiRequest } from './api'

export interface SellerInventoryListParams {
  search?: string
  category?: number
  ordering?: InventoryOrdering
  page?: number
  pageSize?: number
}

export interface SellerMovementListParams {
  movementType?: MovementType
  dateFrom?: string
  dateTo?: string
  ordering?: DateOrdering
  page?: number
  pageSize?: number
}

export interface StockChangeResult {
  inventory: Inventory
  movement: StockMovement
  message: string
}

function listQuery(params: SellerInventoryListParams) {
  return {
    search: params.search,
    category: params.category,
    ordering: params.ordering,
    page: params.page,
    page_size: params.pageSize,
  }
}

export async function listMyInventory(params: SellerInventoryListParams = {}): Promise<Paginated<Inventory>> {
  const response = await apiRequest<Paginated<Inventory>>('/inventory/my/', { query: listQuery(params) })
  return response.data
}

export async function listMyLowStock(params: SellerInventoryListParams = {}): Promise<Paginated<Inventory>> {
  const response = await apiRequest<Paginated<Inventory>>('/inventory/my/low-stock/', { query: listQuery(params) })
  return response.data
}

export async function getMyInventory(productId: number): Promise<Inventory> {
  const response = await apiRequest<{ inventory: Inventory }>(`/inventory/my/${productId}/`)
  return response.data.inventory
}

export async function updateLowStockThreshold(
  productId: number,
  lowStockThreshold: number,
): Promise<{ inventory: Inventory; message: string }> {
  const response = await apiRequest<{ inventory: Inventory }>(`/inventory/my/${productId}/`, {
    method: 'PATCH',
    body: { low_stock_threshold: lowStockThreshold },
  })
  return { inventory: response.data.inventory, message: response.message }
}

async function changeStock(productId: number, action: string, body: object): Promise<StockChangeResult> {
  const response = await apiRequest<{ inventory: Inventory; movement: StockMovement }>(
    `/inventory/my/${productId}/${action}/`,
    { method: 'POST', body },
  )
  return { ...response.data, message: response.message }
}

export function stockIn(productId: number, change: StockIn): Promise<StockChangeResult> {
  return changeStock(productId, 'stock-in', change)
}

export function stockOut(productId: number, change: StockOut): Promise<StockChangeResult> {
  return changeStock(productId, 'stock-out', change)
}

export function adjustMyStock(productId: number, adjustment: StockAdjustment): Promise<StockChangeResult> {
  return changeStock(productId, 'adjust', adjustment)
}

export async function listMyMovements(
  productId: number,
  params: SellerMovementListParams = {},
): Promise<Paginated<StockMovement>> {
  const response = await apiRequest<Paginated<StockMovement>>(`/inventory/my/${productId}/movements/`, {
    query: {
      movement_type: params.movementType,
      date_from: params.dateFrom,
      date_to: params.dateTo,
      ordering: params.ordering,
      page: params.page,
      page_size: params.pageSize,
    },
  })
  return response.data
}
