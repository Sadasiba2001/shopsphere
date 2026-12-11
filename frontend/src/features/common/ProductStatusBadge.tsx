import { Badge } from '../../components/ui/Badge'
import type { ManagedProduct } from '../../types'
import { productStatus } from './productStatus'

export function ProductStatusBadge({ product }: { product: Pick<ManagedProduct, 'is_active' | 'archived_at'> }) {
  const { label, tone } = productStatus(product)
  return <Badge tone={tone}>{label}</Badge>
}
