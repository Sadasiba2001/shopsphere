import type {
  AmountOrdering,
  ItemReturnState,
  Paginated,
  ReturnAction,
  ReturnReason,
  ReturnRequest,
  ReturnStatus,
} from '../types'
import { apiRequest } from './api'

export type ReturnScope = 'customer' | 'seller' | 'admin'

const SCOPE_PATHS: Record<ReturnScope, string> = {
  customer: '/customer/returns/',
  seller: '/returns/seller/',
  admin: '/returns/admin/',
}

export interface ReturnListParams {
  status?: ReturnStatus
  search?: string
  ordering?: AmountOrdering
  page: number
  pageSize: number
}

export interface ReturnActionInput {
  note?: string
  restock?: boolean
}

export interface ReturnResult {
  returnRequest: ReturnRequest
  message: string
}

interface ReturnPayload {
  return_request: ReturnRequest
}

export async function listReturns(
  scope: ReturnScope,
  { status, search, ordering, page, pageSize }: ReturnListParams,
): Promise<Paginated<ReturnRequest>> {
  const response = await apiRequest<Paginated<ReturnRequest>>(SCOPE_PATHS[scope], {
    query: { status, search, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getReturn(scope: ReturnScope, returnId: number): Promise<ReturnRequest> {
  const response = await apiRequest<ReturnPayload>(`${SCOPE_PATHS[scope]}${returnId}/`)
  return response.data.return_request
}

export async function runReturnAction(
  scope: ReturnScope,
  returnId: number,
  action: ReturnAction,
  input?: ReturnActionInput,
): Promise<ReturnResult> {
  const response = await apiRequest<ReturnPayload>(`${SCOPE_PATHS[scope]}${returnId}/${action}/`, {
    method: 'POST',
    body: input,
  })
  return { returnRequest: response.data.return_request, message: response.message }
}

export async function requestReturn(orderItemId: number, reason: ReturnReason, details: string): Promise<ReturnResult> {
  const response = await apiRequest<ReturnPayload>(SCOPE_PATHS.customer, {
    method: 'POST',
    body: { order_item_id: orderItemId, reason, details },
  })
  return { returnRequest: response.data.return_request, message: response.message }
}

export async function listOrderReturnStates(orderId: number): Promise<ItemReturnState[]> {
  const response = await apiRequest<{ items: ItemReturnState[] }>(`${SCOPE_PATHS.customer}order/${orderId}/`)
  return response.data.items
}
