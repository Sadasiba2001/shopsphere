import { createContext, useContext } from 'react'

import type { Shop } from '../../../types'

export type SellerShopStatus = 'loading' | 'missing' | 'ready' | 'error'

export interface SellerShopState {
  shop: Shop | null
  status: SellerShopStatus
  error: string | null
  reload: () => void
  setShop: (shop: Shop) => void
}

export const SellerShopContext = createContext<SellerShopState | null>(null)

export function useSellerShop(): SellerShopState {
  const context = useContext(SellerShopContext)
  if (!context) {
    throw new Error('useSellerShop must be used inside SellerShopProvider')
  }
  return context
}
