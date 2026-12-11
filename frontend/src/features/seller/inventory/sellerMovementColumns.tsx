import { APP_NAME } from '../../../config/brand'
import { Badge } from '../../../components/ui/Badge'
import type { TableColumn } from '../../../components/ui/Table'
import type { Role, StockMovement } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { MOVEMENT_TYPE_LABELS, MOVEMENT_TYPE_TONES } from '../../common/movementTypes'

const ROLE_LABELS: Record<Role, string> = {
  ADMIN: `${APP_NAME} admin`,
  SELLER: 'You',
  CUSTOMER: 'Customer',
}

export const sellerMovementColumns: TableColumn<StockMovement>[] = [
  {
    key: 'date',
    header: 'Date',
    render: (movement) => <span className="text-nowrap">{formatDateTime(movement.created_at)}</span>,
  },
  {
    key: 'type',
    header: 'Type',
    render: (movement) => (
      <Badge tone={MOVEMENT_TYPE_TONES[movement.movement_type]}>{MOVEMENT_TYPE_LABELS[movement.movement_type]}</Badge>
    ),
  },
  {
    key: 'change',
    header: 'Change',
    align: 'right',
    render: (movement) => (
      <span className={movement.change >= 0 ? 'change-positive' : 'change-negative'}>
        {movement.change > 0 ? `+${movement.change}` : movement.change}
      </span>
    ),
  },
  {
    key: 'stock',
    header: 'Stock',
    align: 'right',
    hideOn: 'mobile',
    render: (movement) => (
      <span className="text-nowrap">
        {movement.previous_quantity} → {movement.new_quantity}
      </span>
    ),
  },
  {
    key: 'reason',
    header: 'Reason',
    hideOn: 'tablet',
    render: (movement) => (
      <>
        <div>{movement.reason || '—'}</div>
        {movement.reference && <div className="cell-secondary">Ref {movement.reference}</div>}
      </>
    ),
  },
  {
    key: 'by',
    header: 'By',
    hideOn: 'tablet',
    render: (movement) => (movement.performed_by_role ? ROLE_LABELS[movement.performed_by_role] : 'System'),
  },
]
