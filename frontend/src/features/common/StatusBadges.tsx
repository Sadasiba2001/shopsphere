import { Badge } from '../../components/ui/Badge'

export function ActiveBadge({ active, inactiveLabel = 'Inactive' }: { active: boolean; inactiveLabel?: string }) {
  return <Badge tone={active ? 'success' : 'neutral'}>{active ? 'Active' : inactiveLabel}</Badge>
}

interface StockBadgeProps {
  quantity: number
  isLow?: boolean
}

export function StockBadge({ quantity, isLow }: StockBadgeProps) {
  if (quantity <= 0) {
    return <span className="badge badge-stock-out">Out of stock</span>
  }
  if (isLow) {
    return <span className="badge badge-stock-low">Low stock</span>
  }
  return <span className="badge badge-stock-high">In stock</span>
}
