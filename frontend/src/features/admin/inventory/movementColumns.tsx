import { Link } from 'react-router-dom'

import { Badge } from '../../../components/ui/Badge'
import type { TableColumn } from '../../../components/ui/Table'
import type { AdminStockMovement, Role } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { MOVEMENT_TYPE_LABELS, MOVEMENT_TYPE_TONES } from '../../common/movementTypes'

const ROLE_LABELS: Record<Role, string> = {
  ADMIN: 'Admin',
  SELLER: 'Seller',
  CUSTOMER: 'Customer',
}

function performedBy(movement: AdminStockMovement) {
  if (!movement.performed_by) {
    return <span className="text-muted">System</span>
  }
  return (
    <>
      <div>{formatName(movement.performed_by)}</div>
      {movement.performed_by_role && <div className="cell-secondary">{ROLE_LABELS[movement.performed_by_role]}</div>}
    </>
  )
}

export function movementColumns({ showProduct }: { showProduct: boolean }): TableColumn<AdminStockMovement>[] {
  const columns: TableColumn<AdminStockMovement>[] = [
    {
      key: 'date',
      header: 'Date',
      render: (movement) => <span className="text-nowrap">{formatDateTime(movement.created_at)}</span>,
    },
  ]
  if (showProduct) {
    columns.push({
      key: 'product',
      header: 'Product',
      render: (movement) => (
        <>
          <Link to={`/admin/inventory/${movement.product_id}/options/${movement.variant.id}`} className="cell-primary">
            Product #{movement.product_id}
          </Link>
          {movement.variant.label && <div className="cell-secondary">{movement.variant.label}</div>}
          <div className="cell-secondary">{movement.shop.name}</div>
        </>
      ),
    })
  }
  columns.push(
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
      render: performedBy,
    },
  )
  return columns
}
