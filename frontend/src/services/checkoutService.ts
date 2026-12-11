import type { CheckoutPreview } from '../types'
import { apiRequest } from './api'

export async function previewCheckout(addressId: number, couponCode: string): Promise<CheckoutPreview> {
  const response = await apiRequest<{ checkout: CheckoutPreview }>('/customer/checkout/preview/', {
    method: 'POST',
    body: { address_id: addressId, coupon_code: couponCode },
  })
  return response.data.checkout
}
