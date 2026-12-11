import { useMemo } from 'react'
import { Outlet } from 'react-router-dom'

import { useActiveCategories } from '../features/common/useActiveCategories'
import { CartProvider } from '../features/customer/cart/CartProvider'
import { StoreCategoriesContext } from '../features/customer/catalog/storeCategoriesState'
import { StoreFooter } from '../features/customer/layout/StoreFooter'
import { StoreHeader } from '../features/customer/layout/StoreHeader'
import { WishlistProvider } from '../features/customer/wishlist/WishlistProvider'

export function CustomerLayout() {
  const { categories, categoriesError, categoriesLoading, reloadCategories } = useActiveCategories()
  const storeCategories = useMemo(
    () => ({ categories, categoriesError, categoriesLoading, reloadCategories }),
    [categories, categoriesError, categoriesLoading, reloadCategories],
  )

  return (
    <StoreCategoriesContext.Provider value={storeCategories}>
      <CartProvider>
        <WishlistProvider>
          <div className="store-shell">
            <a href="#store-main" className="skip-link">
              Skip to content
            </a>
            <StoreHeader />
            <main id="store-main" className="store-main">
              <Outlet />
            </main>
            <StoreFooter />
          </div>
        </WishlistProvider>
      </CartProvider>
    </StoreCategoriesContext.Provider>
  )
}
