import { createContext, useContext } from 'react'

import type { CategoryNode } from '../../../types'

export interface StoreCategories {
  categories: CategoryNode[]
  categoriesLoading: boolean
  categoriesError: string | null
  reloadCategories: () => void
}

export const StoreCategoriesContext = createContext<StoreCategories | null>(null)

export function useStoreCategories(): StoreCategories {
  const context = useContext(StoreCategoriesContext)
  if (!context) {
    throw new Error('useStoreCategories must be used inside CustomerLayout')
  }
  return context
}
