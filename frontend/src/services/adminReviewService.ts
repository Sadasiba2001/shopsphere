import type { AdminReview, Paginated, RatingOrdering } from '../types'
import { apiRequest } from './api'

export interface AdminReviewParams {
  search?: string
  rating?: number
  isActive?: boolean
  ordering?: RatingOrdering
  page: number
  pageSize: number
}

export interface ModerationResult {
  review: AdminReview
  message: string
}

export async function listAdminReviews(params: AdminReviewParams): Promise<Paginated<AdminReview>> {
  const response = await apiRequest<Paginated<AdminReview>>('/reviews/admin/', {
    query: {
      search: params.search,
      rating: params.rating,
      is_active: params.isActive,
      ordering: params.ordering,
      page: params.page,
      page_size: params.pageSize,
    },
  })
  return response.data
}

export async function getAdminReview(reviewId: number): Promise<AdminReview> {
  const response = await apiRequest<{ review: AdminReview }>(`/reviews/admin/${reviewId}/`)
  return response.data.review
}

export async function moderateReview(reviewId: number, activate: boolean, reason: string): Promise<ModerationResult> {
  const action = activate ? 'activate' : 'deactivate'
  const response = await apiRequest<{ review: AdminReview }>(`/reviews/admin/${reviewId}/${action}/`, {
    method: 'POST',
    body: { reason },
  })
  return { review: response.data.review, message: response.message }
}
