import type { DeliveryPricing, Paginated } from '../types'
import { apiRequest } from './api'

export interface DeliveryPricingInput {
  charge: string
  free_delivery_minimum: string | null
}

export async function listDeliveryPricing(page: number, pageSize: number): Promise<Paginated<DeliveryPricing>> {
  const response = await apiRequest<Paginated<DeliveryPricing>>('/delivery/admin/pricing/', {
    query: { page, page_size: pageSize },
  })
  return response.data
}

export async function saveDeliveryPricing(
  input: DeliveryPricingInput,
): Promise<{ pricing: DeliveryPricing; message: string }> {
  const response = await apiRequest<{ pricing: DeliveryPricing }>('/delivery/admin/pricing/', {
    method: 'POST',
    body: input,
  })
  return { pricing: response.data.pricing, message: response.message }
}
