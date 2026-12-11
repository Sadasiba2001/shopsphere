import { Outlet } from 'react-router-dom'

import { SellerShopProvider } from '../features/seller/shop/SellerShopProvider'
import { PanelShell, type NavSection } from './PanelShell'

const NAV_SECTIONS: NavSection[] = [
  {
    items: [{ label: 'Dashboard', icon: 'dashboard', to: '/seller/dashboard' }],
  },
  {
    items: [
      {
        label: 'My Shop',
        icon: 'store',
        to: '/seller/shop',
        isActive: (pathname) => pathname.startsWith('/seller/shop'),
      },
    ],
  },
  {
    items: [
      {
        label: 'All Products',
        icon: 'package',
        to: '/seller/products',
        isActive: (pathname) => pathname.startsWith('/seller/products') && pathname !== '/seller/products/new',
      },
    ],
  },
  {
    items: [
      {
        label: 'Stock Levels',
        icon: 'layers',
        to: '/seller/inventory',
        isActive: (pathname) => pathname.startsWith('/seller/inventory'),
      },
    ],
  },
  {
    items: [
      {
        label: 'Orders',
        icon: 'receipt',
        to: '/seller/orders',
        isActive: (pathname) => pathname.startsWith('/seller/orders'),
      },
      {
        label: 'Returns',
        icon: 'undo',
        to: '/seller/returns',
        isActive: (pathname) => pathname.startsWith('/seller/returns'),
      },
      { label: 'Reviews', icon: 'star', to: '/seller/reviews' },
    ],
  },
]

export function SellerLayout() {
  return (
    <SellerShopProvider>
      <PanelShell
        navSections={NAV_SECTIONS}
        panelTitle="Seller centre"
        roleLabel="Seller"
        settingsPath="/seller/profile"
      >
        <Outlet />
      </PanelShell>
    </SellerShopProvider>
  )
}
