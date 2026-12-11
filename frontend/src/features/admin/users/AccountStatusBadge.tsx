import { Badge } from '../../../components/ui/Badge'
import type { AccountStatus } from '../../../types'
import { ACCOUNT_STATUS_LABELS, ACCOUNT_STATUS_TONES } from './accountStatus'

export function AccountStatusBadge({ status }: { status: AccountStatus }) {
  return <Badge tone={ACCOUNT_STATUS_TONES[status]}>{ACCOUNT_STATUS_LABELS[status]}</Badge>
}
