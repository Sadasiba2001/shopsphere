import type {
  AccountDeletionEligibility,
  AccountDeletionInput,
  CustomerRegistration,
  LoginResult,
  PasswordChange,
  PasswordReset,
  ProfileChanges,
  SellerRegistration,
  User,
} from '../types'
import { apiRequest, clearTokens, saveTokens } from './api'

export async function login(email: string, password: string): Promise<User> {
  const response = await apiRequest<LoginResult>('/users/login/', {
    method: 'POST',
    body: { email, password },
    auth: false,
  })
  saveTokens(response.data.tokens)
  return response.data.user
}

export function logout(): void {
  clearTokens()
}

export async function getProfile(): Promise<User> {
  const response = await apiRequest<{ user: User }>('/users/me/')
  return response.data.user
}

export async function updateProfile(changes: ProfileChanges): Promise<User> {
  const response = await apiRequest<{ user: User }>('/users/me/', { method: 'PATCH', body: changes })
  return response.data.user
}

export async function changePassword(change: PasswordChange): Promise<string> {
  const response = await apiRequest<null>('/users/change-password/', { method: 'POST', body: change })
  return response.message
}

export async function getAccountDeletionEligibility(): Promise<AccountDeletionEligibility> {
  const response = await apiRequest<{ eligibility: AccountDeletionEligibility }>('/users/me/deletion/')
  return response.data.eligibility
}

export async function deleteAccount(input: AccountDeletionInput): Promise<string> {
  const response = await apiRequest<null>('/users/me/deletion/', { method: 'POST', body: input })
  return response.message
}

export async function registerCustomer(registration: CustomerRegistration): Promise<User> {
  const response = await apiRequest<{ user: User }>('/users/register/customer/', {
    method: 'POST',
    body: registration,
    auth: false,
  })
  return response.data.user
}

export async function registerSeller(registration: SellerRegistration): Promise<User> {
  const response = await apiRequest<{ user: User }>('/users/register/seller/', {
    method: 'POST',
    body: registration,
    auth: false,
  })
  return response.data.user
}

export async function requestPasswordReset(email: string): Promise<string> {
  const response = await apiRequest<null>('/users/forgot-password/', { method: 'POST', body: { email }, auth: false })
  return response.message
}

export async function resetPassword(reset: PasswordReset): Promise<string> {
  const response = await apiRequest<null>('/users/reset-password/', { method: 'POST', body: reset, auth: false })
  return response.message
}
