import { Badge } from '../../components/ui/Badge'
import type { ShopStatus } from '../../types'
import { SHOP_STATUS_LABELS, SHOP_STATUS_TONES } from './shopStatus'

export function ShopStatusBadge({ status }: { status: ShopStatus }) {
  return <Badge tone={SHOP_STATUS_TONES[status]}>{SHOP_STATUS_LABELS[status]}</Badge>
}
