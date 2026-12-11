import { Badge } from '../../components/ui/Badge'
import type { ReturnStatus } from '../../types'
import { RETURN_STATUS_LABELS, RETURN_STATUS_TONES } from './returnStatus'

export function ReturnStatusBadge({ status }: { status: ReturnStatus }) {
  return <Badge tone={RETURN_STATUS_TONES[status]}>{RETURN_STATUS_LABELS[status]}</Badge>
}
