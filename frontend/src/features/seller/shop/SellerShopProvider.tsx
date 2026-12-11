import { useMemo, type ReactNode } from 'react'

import { useAsync } from '../../../hooks/useAsync'
import { getMyShop } from '../../../services/sellerShopService'
import { SellerShopContext, type SellerShopState } from './sellerShopState'

export function SellerShopProvider({ children }: { children: ReactNode }) {
  const { data, error, errorStatus, loading, reload, setData } = useAsync(getMyShop)

  const value = useMemo<SellerShopState>(() => {
    const status = loading ? 'loading' : errorStatus === 404 ? 'missing' : error ? 'error' : 'ready'
    return {
      shop: data,
      status,
      error: status === 'error' ? error : null,
      reload,
      setShop: setData,
    }
  }, [data, error, errorStatus, loading, reload, setData])

  return <SellerShopContext.Provider value={value}>{children}</SellerShopContext.Provider>
}
