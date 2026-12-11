import { createContext, useContext } from 'react'

export interface WishlistState {
  productIds: ReadonlySet<number>
  add: (productId: number) => Promise<string>
  remove: (productId: number) => Promise<string>
}

export const WishlistContext = createContext<WishlistState | null>(null)

export function useWishlist(): WishlistState {
  const context = useContext(WishlistContext)
  if (!context) {
    throw new Error('useWishlist must be used inside WishlistProvider')
  }
  return context
}
