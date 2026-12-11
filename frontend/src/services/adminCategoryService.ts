import type { AdminCategory, AdminCategoryDetail, CategoryDeletion, CategoryInput, Paginated } from '../types'
import { apiRequest } from './api'

export interface CategoryListParams {
  isActive?: boolean
  parent?: number
  page?: number
  pageSize?: number
}

export interface CategoryActionResult {
  category: AdminCategory
  message: string
}

export async function listCategories(params: CategoryListParams = {}): Promise<Paginated<AdminCategory>> {
  const response = await apiRequest<Paginated<AdminCategory>>('/categories/admin/', {
    query: { is_active: params.isActive, parent: params.parent, page: params.page, page_size: params.pageSize },
  })
  return response.data
}

export async function listAllCategories(): Promise<AdminCategory[]> {
  const response = await apiRequest<{ categories: AdminCategory[] }>('/categories/admin/tree/')
  return response.data.categories
}

export async function getCategory(categoryId: number): Promise<AdminCategoryDetail> {
  const response = await apiRequest<{ category: AdminCategoryDetail }>(`/categories/admin/${categoryId}/`)
  return response.data.category
}

export async function createCategory(input: CategoryInput): Promise<CategoryActionResult> {
  const response = await apiRequest<{ category: AdminCategory }>('/categories/admin/', { method: 'POST', body: input })
  return { category: response.data.category, message: response.message }
}

export async function updateCategory(categoryId: number, changes: CategoryInput): Promise<CategoryActionResult> {
  const response = await apiRequest<{ category: AdminCategory }>(`/categories/admin/${categoryId}/`, {
    method: 'PATCH',
    body: changes,
  })
  return { category: response.data.category, message: response.message }
}

export async function deleteCategory(categoryId: number): Promise<string> {
  const response = await apiRequest<CategoryDeletion>(`/categories/admin/${categoryId}/`, { method: 'DELETE' })
  return response.message
}

export async function deleteCategories(categoryIds: number[]): Promise<string> {
  const response = await apiRequest<CategoryDeletion>('/categories/admin/bulk-delete/', {
    method: 'POST',
    body: { categories: categoryIds },
  })
  return response.message
}

export async function moveCategoryProducts(
  categoryId: number,
  targetId: number,
  productIds?: number[],
): Promise<string> {
  const response = await apiRequest<{ moved: number }>(`/categories/admin/${categoryId}/move-products/`, {
    method: 'POST',
    body: { category: targetId, products: productIds },
  })
  return response.message
}
