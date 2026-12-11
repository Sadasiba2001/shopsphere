import { useCallback } from 'react'

import { useAsync } from '../../hooks/useAsync'
import { listActiveCategories } from '../../services/categoryService'
import type { CategoryNode } from '../../types'

const NO_CATEGORIES: CategoryNode[] = []

export function useActiveCategories({ isLeaf }: { isLeaf?: boolean } = {}) {
  const loadCategories = useCallback(() => listActiveCategories({ isLeaf }), [isLeaf])
  const { data, error, loading, reload } = useAsync(loadCategories)
  return {
    categories: data ?? NO_CATEGORIES,
    categoriesError: error,
    categoriesLoading: loading,
    reloadCategories: reload,
  }
}
