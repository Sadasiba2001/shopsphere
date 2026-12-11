import type { IconName } from '../../../components/common/Icon'

export interface AccountLink {
  to: string
  label: string
  icon: IconName
}

export const ACCOUNT_LINKS: AccountLink[] = [
  { to: '/my-profile', label: 'My profile', icon: 'user' },
  { to: '/my-addresses', label: 'My addresses', icon: 'mapPin' },
  { to: '/my-orders', label: 'My orders', icon: 'receipt' },
  { to: '/my-returns', label: 'My returns', icon: 'undo' },
  { to: '/my-wishlist', label: 'My wishlist', icon: 'heart' },
  { to: '/my-reviews', label: 'My reviews', icon: 'star' },
]
