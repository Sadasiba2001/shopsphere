import { useCallback, useMemo, type ReactNode } from 'react'

import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { getCart } from '../../../services/cartService'
import type { Cart } from '../../../types'
import { CartContext } from './cartState'

export function CartProvider({ children }: { children: ReactNode }) {
  const { user, status } = useAuth()
  const customerId = status === 'authenticated' && user?.role === 'CUSTOMER' ? user.id : null
  const loadCart = useCallback(
    (): Promise<Cart | null> => (customerId === null ? Promise.resolve(null) : getCart()),
    [customerId],
  )
  const { data, setData } = useAsync(loadCart)

  const value = useMemo(
    () => ({
      cart: data,
      enabled: customerId !== null,
      itemCount: data?.item_count ?? 0,
      setCart: setData,
    }),
    [data, customerId, setData],
  )

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}
