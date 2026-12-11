import { useCallback, useMemo, type ReactNode } from 'react'

import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { ApiError } from '../../../services/api'
import { addToWishlist, getWishlistProductIds, removeFromWishlist } from '../../../services/wishlistService'
import { WishlistContext } from './wishlistState'

async function removeIfPresent(productId: number): Promise<string> {
  try {
    return await removeFromWishlist(productId)
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return 'Removed from your wishlist.'
    }
    throw error
  }
}

export function WishlistProvider({ children }: { children: ReactNode }) {
  const { user, status } = useAuth()
  const customerId = status === 'authenticated' && user?.role === 'CUSTOMER' ? user.id : null
  const loadIds = useCallback(
    (): Promise<number[]> => (customerId === null ? Promise.resolve([]) : getWishlistProductIds()),
    [customerId],
  )
  const { data, setData } = useAsync(loadIds)

  const value = useMemo(
    () => ({
      productIds: new Set(data),
      add: async (productId: number) => {
        const message = await addToWishlist(productId)
        setData(await getWishlistProductIds())
        return message
      },
      remove: async (productId: number) => {
        const message = await removeIfPresent(productId)
        setData(await getWishlistProductIds())
        return message
      },
    }),
    [data, setData],
  )

  return <WishlistContext.Provider value={value}>{children}</WishlistContext.Provider>
}
