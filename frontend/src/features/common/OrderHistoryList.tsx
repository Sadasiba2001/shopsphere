import type { AdminOrderHistoryEntry, OrderHistoryEntry } from '../../types'
import { formatDateTime } from '../../utils/formatDate'
import { ORDER_STATUS_LABELS } from './orderStatus'

function describe(entry: OrderHistoryEntry): string {
  const target = ORDER_STATUS_LABELS[entry.new_status]
  if (!entry.previous_status) {
    return 'Order placed'
  }
  const subject = entry.product_name ?? 'Order'
  return `${subject}: ${ORDER_STATUS_LABELS[entry.previous_status]} → ${target}`
}

type HistoryEntry = OrderHistoryEntry & Partial<Pick<AdminOrderHistoryEntry, 'changed_by'>>

function changedBy(entry: HistoryEntry): string | null {
  const actor = entry.changed_by
  return actor ? `${actor.email} (${actor.role.toLowerCase()})` : null
}

export function OrderHistoryList({ history }: { history: HistoryEntry[] }) {
  if (history.length === 0) {
    return <p className="cell-secondary">No status changes recorded yet.</p>
  }
  return (
    <ol className="order-timeline">
      {history.map((entry) => (
        <li key={entry.id} className="order-timeline-entry">
          <span className="cell-primary">{describe(entry)}</span>
          <span className="cell-secondary">{formatDateTime(entry.created_at)}</span>
          {entry.changed_by && <span className="cell-secondary">By {changedBy(entry)}</span>}
          {entry.reason && <span className="text-pre-wrap">Reason: {entry.reason}</span>}
        </li>
      ))}
    </ol>
  )
}
