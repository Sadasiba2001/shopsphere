import { Link } from 'react-router-dom'

import { Alert } from '../../../components/ui/Alert'
import type { Shop } from '../../../types'

const LOCKED_MESSAGES: Record<Exclude<Shop['approval_status'], 'APPROVED'>, string> = {
  DRAFT: 'Your shop is still a draft. Complete it and submit it for approval to start adding and editing products.',
  PENDING: 'Your shop is waiting for approval. You can add and edit products once an admin approves it.',
  REJECTED: 'Your shop application was rejected. Fix the details and resubmit it to start selling.',
  SUSPENDED: 'Your shop is suspended, so products and stock are read-only until an admin reactivates it.',
  CLOSED: 'Your shop is closed and can no longer sell.',
}

export function SellingLockedNotice({ shop }: { shop: Shop }) {
  if (shop.can_sell || shop.approval_status === 'APPROVED') {
    return null
  }
  return (
    <Alert
      tone="warning"
      title="Selling is locked"
      action={
        <Link to={`/seller/shop/${shop.id}`} className="btn btn-secondary">
          View shop status
        </Link>
      }
    >
      {LOCKED_MESSAGES[shop.approval_status]}
    </Alert>
  )
}
