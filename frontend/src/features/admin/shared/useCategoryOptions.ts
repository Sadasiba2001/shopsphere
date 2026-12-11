import { useAsync } from '../../../hooks/useAsync'
import { listAllCategories } from '../../../services/adminCategoryService'
import type { AdminCategory } from '../../../types'

const NO_CATEGORIES: AdminCategory[] = []

export function useCategoryOptions() {
  const { data, error, loading } = useAsync(listAllCategories)
  return { categories: data ?? NO_CATEGORIES, categoriesError: error, categoriesLoading: loading }
}
