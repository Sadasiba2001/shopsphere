import type { AssistantAnswer } from '../types'
import { apiRequest } from './api'

export async function askShoppingAssistant(message: string, productIds: number[] = []): Promise<AssistantAnswer> {
  const response = await apiRequest<AssistantAnswer>('/ai/shopping-assistant/', {
    method: 'POST',
    body: { message, product_ids: productIds },
  })
  return response.data
}
