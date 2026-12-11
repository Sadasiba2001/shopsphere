import type { Address, AddressCreateInput, AddressInput, Paginated } from '../types'
import { apiRequest } from './api'

export interface AddressResult {
  address: Address
  message: string
}

export async function listAddresses(params: { page?: number; pageSize?: number } = {}): Promise<Paginated<Address>> {
  const response = await apiRequest<Paginated<Address>>('/customer/addresses/', {
    query: { page: params.page, page_size: params.pageSize },
  })
  return response.data
}

export async function createAddress(input: AddressCreateInput): Promise<AddressResult> {
  const response = await apiRequest<{ address: Address }>('/customer/addresses/', { method: 'POST', body: input })
  return { address: response.data.address, message: response.message }
}

export async function updateAddress(addressId: number, changes: AddressInput): Promise<AddressResult> {
  const response = await apiRequest<{ address: Address }>(`/customer/addresses/${addressId}/`, {
    method: 'PATCH',
    body: changes,
  })
  return { address: response.data.address, message: response.message }
}

export async function deleteAddress(addressId: number): Promise<string> {
  const response = await apiRequest<null>(`/customer/addresses/${addressId}/`, { method: 'DELETE' })
  return response.message
}

export async function setDefaultAddress(addressId: number): Promise<AddressResult> {
  const response = await apiRequest<{ address: Address }>(`/customer/addresses/${addressId}/set-default/`, {
    method: 'POST',
  })
  return { address: response.data.address, message: response.message }
}
