import { createContext, useContext } from 'react'

import type { Cart } from '../../../types'

export interface CartState {
  cart: Cart | null
  enabled: boolean
  itemCount: number
  setCart: (cart: Cart) => void
}

export const CartContext = createContext<CartState | null>(null)

export function useCart(): CartState {
  const context = useContext(CartContext)
  if (!context) {
    throw new Error('useCart must be used inside CartProvider')
  }
  return context
}
