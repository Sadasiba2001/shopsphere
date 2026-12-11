import type { ButtonVariant } from '../../../components/ui/Button'
import type { ShopStatus } from '../../../types'

export type ShopAction = 'approve' | 'reject' | 'suspend' | 'reactivate'

export const SHOP_ACTIONS_BY_STATUS: Record<ShopStatus, ShopAction[]> = {
  DRAFT: [],
  PENDING: ['approve', 'reject'],
  APPROVED: ['suspend'],
  REJECTED: [],
  SUSPENDED: ['reactivate'],
  CLOSED: [],
}

interface ShopActionConfig {
  buttonLabel: string
  buttonVariant: ButtonVariant
  dialogTitle: string
  confirmLabel: string
  requiresReason: boolean
  reasonLabel?: string
  reasonPlaceholder?: string
  describe: (shopName: string) => string
}

export const SHOP_ACTION_CONFIG: Record<ShopAction, ShopActionConfig> = {
  approve: {
    buttonLabel: 'Approve shop',
    buttonVariant: 'success',
    dialogTitle: 'Approve shop',
    confirmLabel: 'Approve shop',
    requiresReason: false,
    describe: (shopName) => `${shopName} will be approved and the seller can start selling straight away.`,
  },
  reject: {
    buttonLabel: 'Reject',
    buttonVariant: 'danger',
    dialogTitle: 'Reject shop application',
    confirmLabel: 'Reject application',
    requiresReason: true,
    reasonLabel: 'Reason for rejection',
    reasonPlaceholder: 'Tell the seller what to fix before resubmitting',
    describe: (shopName) =>
      `${shopName} will be rejected. The seller sees your reason and can resubmit the application.`,
  },
  suspend: {
    buttonLabel: 'Suspend shop',
    buttonVariant: 'danger',
    dialogTitle: 'Suspend shop',
    confirmLabel: 'Suspend shop',
    requiresReason: true,
    reasonLabel: 'Reason for suspension',
    reasonPlaceholder: 'Explain why the shop is being suspended',
    describe: (shopName) =>
      `${shopName} will stop selling immediately, and its products will be hidden from customers until you reactivate it.`,
  },
  reactivate: {
    buttonLabel: 'Reactivate shop',
    buttonVariant: 'success',
    dialogTitle: 'Reactivate shop',
    confirmLabel: 'Reactivate shop',
    requiresReason: false,
    describe: (shopName) => `${shopName} will be approved again and can resume selling. The suspension reason will be cleared.`,
  },
}

export const ADMIN_REASON_MAX_LENGTH = 1000
