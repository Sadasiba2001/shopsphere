import { Outlet } from 'react-router-dom'

import { PanelShell, type NavSection } from './PanelShell'

const NAV_SECTIONS: NavSection[] = [
  {
    items: [
      { label: 'Dashboard', icon: 'dashboard', to: '/admin/dashboard' },
      {
        label: 'User Management',
        icon: 'users',
        to: '/admin/users',
        isActive: (pathname) => pathname.startsWith('/admin/users'),
      },
    ],
  },
  {
    items: [
      {
        label: 'All Shops',
        icon: 'store',
        to: '/admin/shops',
        isActive: (pathname) => pathname.startsWith('/admin/shops') && pathname !== '/admin/shops/pending',
      },
      { label: 'Pending Approvals', icon: 'clock', to: '/admin/shops/pending' },
    ],
  },
  {
    items: [
      {
        label: 'Product Management',
        icon: 'package',
        to: '/admin/products',
        isActive: (pathname) => pathname.startsWith('/admin/products'),
      },
      {
        label: 'Categories',
        icon: 'tag',
        to: '/admin/categories',
        isActive: (pathname) => pathname.startsWith('/admin/categories'),
      },
    ],
  },
  {
    items: [
      {
        label: 'Stock Levels',
        icon: 'layers',
        to: '/admin/inventory',
        isActive: (pathname) =>
          pathname.startsWith('/admin/inventory') && pathname !== '/admin/inventory/movements',
      },
      { label: 'Stock Movements', icon: 'history', to: '/admin/inventory/movements' },
    ],
  },
  {
    items: [
      {
        label: 'Orders',
        icon: 'receipt',
        to: '/admin/orders',
        isActive: (pathname) => pathname.startsWith('/admin/orders'),
      },
      {
        label: 'Returns',
        icon: 'undo',
        to: '/admin/returns',
        isActive: (pathname) => pathname.startsWith('/admin/returns'),
      },
      {
        label: 'Payments',
        icon: 'creditCard',
        to: '/admin/payments',
        isActive: (pathname) => pathname.startsWith('/admin/payments'),
      },
      {
        label: 'Reviews',
        icon: 'star',
        to: '/admin/reviews',
        isActive: (pathname) => pathname.startsWith('/admin/reviews'),
      },
      {
        label: 'Coupons',
        icon: 'tag',
        to: '/admin/coupons',
        isActive: (pathname) => pathname.startsWith('/admin/coupons'),
      },
      { label: 'Delivery Charges', icon: 'truck', to: '/admin/delivery' },
    ],
  },
]

export function AdminLayout() {
  return (
    <PanelShell
      navSections={NAV_SECTIONS}
      panelTitle="Admin panel"
      roleLabel="Administrator"
      settingsPath="/admin/profile"
    >
      <Outlet />
    </PanelShell>
  )
}
