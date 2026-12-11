import type { ReturnHistoryEntry } from '../../types'
import { formatDateTime } from '../../utils/formatDate'
import { RETURN_STATUS_LABELS } from './returnStatus'

function changedBy(entry: ReturnHistoryEntry): string | null {
  if (entry.changed_by) {
    return `${entry.changed_by.email} (${entry.changed_by.role.toLowerCase()})`
  }
  return entry.changed_by_role?.toLowerCase() ?? null
}

export function ReturnHistoryList({ history }: { history: ReturnHistoryEntry[] }) {
  return (
    <ol className="order-timeline">
      {history.map((entry) => {
        const actor = changedBy(entry)
        return (
          <li key={entry.id} className="order-timeline-entry">
            <span className="cell-primary">{RETURN_STATUS_LABELS[entry.new_status]}</span>
            <span className="cell-secondary">
              {formatDateTime(entry.created_at)}
              {actor && ` · By ${actor}`}
            </span>
            {entry.note && <span className="text-pre-wrap">{entry.note}</span>}
          </li>
        )
      })}
    </ol>
  )
}
