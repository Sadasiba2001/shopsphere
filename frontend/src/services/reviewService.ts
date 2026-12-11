import type {
  CustomerReview,
  Paginated,
  RatingOrdering,
  Review,
  ReviewInput,
  ReviewStatus,
  SellerReview,
} from '../types'
import { apiRequest } from './api'

export interface ReviewResult {
  review: CustomerReview
  message: string
}

export async function listProductReviews(slug: string, page: number, pageSize: number): Promise<Paginated<Review>> {
  const response = await apiRequest<Paginated<Review>>(`/products/${slug}/reviews/`, {
    query: { page, page_size: pageSize },
  })
  return response.data
}

export async function listMyReviews(page: number, pageSize: number): Promise<Paginated<CustomerReview>> {
  const response = await apiRequest<Paginated<CustomerReview>>('/customer/reviews/', {
    query: { page, page_size: pageSize },
  })
  return response.data
}

export async function getReviewStatus(productId: number): Promise<ReviewStatus> {
  const response = await apiRequest<ReviewStatus>(`/customer/reviews/product/${productId}/`)
  return response.data
}

export async function createReview(productId: number, input: ReviewInput): Promise<ReviewResult> {
  const response = await apiRequest<{ review: CustomerReview }>('/customer/reviews/', {
    method: 'POST',
    body: { product_id: productId, ...input },
  })
  return { review: response.data.review, message: response.message }
}

export async function updateReview(reviewId: number, input: ReviewInput): Promise<ReviewResult> {
  const response = await apiRequest<{ review: CustomerReview }>(`/customer/reviews/${reviewId}/`, {
    method: 'PATCH',
    body: input,
  })
  return { review: response.data.review, message: response.message }
}

export async function deleteReview(reviewId: number): Promise<string> {
  const response = await apiRequest(`/customer/reviews/${reviewId}/`, { method: 'DELETE' })
  return response.message
}

export interface SellerReviewParams {
  rating?: number
  ordering?: RatingOrdering
  page: number
  pageSize: number
}

export async function listSellerReviews({
  rating,
  ordering,
  page,
  pageSize,
}: SellerReviewParams): Promise<Paginated<SellerReview>> {
  const response = await apiRequest<Paginated<SellerReview>>('/reviews/seller/', {
    query: { rating, ordering, page, page_size: pageSize },
  })
  return response.data
}
