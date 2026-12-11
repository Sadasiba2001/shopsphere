import type { AccountStatus, AdminUser, NameOrdering, Paginated, Role, UserAdminAction } from '../types'
import { apiRequest } from './api'

export interface AdminUserListParams {
  search?: string
  role?: Role
  status?: AccountStatus
  ordering?: NameOrdering
  page?: number
  pageSize?: number
}

export interface AdminUserDetail {
  user: AdminUser
  actions: UserAdminAction[]
}

export type AccountAction = 'suspend' | 'deactivate' | 'reactivate'

export async function listUsers({
  search,
  role,
  status,
  ordering,
  page,
  pageSize,
}: AdminUserListParams = {}): Promise<
  Paginated<AdminUser>
> {
  const response = await apiRequest<Paginated<AdminUser>>('/users/admin/', {
    query: { search, role, status, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getUser(userId: number): Promise<AdminUserDetail> {
  return (await apiRequest<AdminUserDetail>(`/users/admin/${userId}/`)).data
}

export async function changeAccountStatus(
  userId: number,
  action: AccountAction,
  reason: string,
): Promise<{ detail: AdminUserDetail; message: string }> {
  const response = await apiRequest<AdminUserDetail>(`/users/admin/${userId}/${action}/`, {
    method: 'POST',
    body: { reason },
  })
  return { detail: response.data, message: response.message }
}
