import type { CategoryNode } from '../types'
import { apiRequest } from './api'

interface ActiveCategoryParams {
  isLeaf?: boolean
}

export async function listActiveCategories(params: ActiveCategoryParams = {}): Promise<CategoryNode[]> {
  const response = await apiRequest<{ categories: CategoryNode[] }>('/categories/', { query: { is_leaf: params.isLeaf } })
  return response.data.categories
}
