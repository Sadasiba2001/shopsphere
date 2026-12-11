import type { CodeOrdering, Coupon, CouponInput, Paginated } from '../types'
import { apiRequest } from './api'

export interface CouponListParams {
  search?: string
  isActive?: boolean
  ordering?: CodeOrdering
  page: number
  pageSize: number
}

export interface CouponResult {
  coupon: Coupon
  message: string
}

async function couponRequest(path: string, method: 'GET' | 'POST' | 'PATCH', body?: CouponInput): Promise<CouponResult> {
  const response = await apiRequest<{ coupon: Coupon }>(`/coupons/admin/${path}`, { method, body })
  return { coupon: response.data.coupon, message: response.message }
}

export async function listCoupons({
  search,
  isActive,
  ordering,
  page,
  pageSize,
}: CouponListParams): Promise<Paginated<Coupon>> {
  const response = await apiRequest<Paginated<Coupon>>('/coupons/admin/', {
    query: { search, is_active: isActive, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getCoupon(couponId: number): Promise<Coupon> {
  return (await couponRequest(`${couponId}/`, 'GET')).coupon
}

export function createCoupon(input: CouponInput): Promise<CouponResult> {
  return couponRequest('', 'POST', input)
}

export function updateCoupon(couponId: number, input: CouponInput): Promise<CouponResult> {
  return couponRequest(`${couponId}/`, 'PATCH', input)
}

export function setCouponActive(couponId: number, active: boolean): Promise<CouponResult> {
  return couponRequest(`${couponId}/${active ? 'activate' : 'deactivate'}/`, 'POST')
}
