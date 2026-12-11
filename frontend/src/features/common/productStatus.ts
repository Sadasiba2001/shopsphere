import type { BadgeTone, ManagedProduct } from '../../types'

export const PRODUCT_STATUS_OPTIONS = [
  { value: 'true', label: 'Active' },
  { value: 'false', label: 'Inactive' },
  { value: 'archived', label: 'Archived' },
]

export function productStatusValue({ isActive, archived }: { isActive?: boolean; archived?: boolean }): string {
  if (archived) {
    return 'archived'
  }
  return isActive === undefined ? '' : String(isActive)
}

export function parseProductStatus(value: string | null): { isActive?: boolean; archived?: boolean } {
  switch (value) {
    case 'true':
      return { isActive: true }
    case 'false':
      return { isActive: false }
    case 'archived':
      return { archived: true }
    default:
      return {}
  }
}

export function productStatus(product: Pick<ManagedProduct, 'is_active' | 'archived_at'>): {
  label: string
  tone: BadgeTone
} {
  if (product.archived_at) {
    return { label: 'Archived', tone: 'warning' }
  }
  return product.is_active ? { label: 'Active', tone: 'success' } : { label: 'Inactive', tone: 'neutral' }
}
