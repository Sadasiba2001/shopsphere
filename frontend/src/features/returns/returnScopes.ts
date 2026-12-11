import type { ButtonVariant } from '../../components/ui/Button'
import type { ReturnScope } from '../../services/returnService'
import type { ReturnAction } from '../../types'

interface ReturnScopeConfig {
  listPath: string
  orderPath: string
  title: string
  emptyMessage: string
}

export const RETURN_SCOPES: Record<ReturnScope, ReturnScopeConfig> = {
  customer: {
    listPath: '/my-returns',
    orderPath: '/my-orders',
    title: 'My returns',
    emptyMessage: "You haven't requested any returns.",
  },
  seller: {
    listPath: '/seller/returns',
    orderPath: '/seller/orders',
    title: 'Returns',
    emptyMessage: 'No return requests for your shop.',
  },
  admin: {
    listPath: '/admin/returns',
    orderPath: '/admin/orders',
    title: 'Returns',
    emptyMessage: 'No return requests yet.',
  },
}

export interface ReturnActionConfig {
  label: string
  variant: ButtonVariant
  message: string
  noteLabel?: string
  noteRequired?: boolean
}

export const RETURN_ACTIONS: Record<ReturnScope, Partial<Record<ReturnAction, ReturnActionConfig>>> = {
  customer: {
    cancel: {
      label: 'Cancel return',
      variant: 'danger',
      message: "Keep the item and cancel this return? You won't get a refund for it.",
    },
  },
  seller: {
    accept: {
      label: 'Accept return',
      variant: 'success',
      message: 'Tell the admin that you agree with this return.',
      noteLabel: 'Note (optional)',
    },
    reject: {
      label: 'Dispute return',
      variant: 'danger',
      message: "Explain why the item shouldn't be returned. An admin makes the final decision.",
      noteLabel: 'Reason',
      noteRequired: true,
    },
  },
  admin: {
    approve: {
      label: 'Approve return',
      variant: 'success',
      message: 'The customer is asked to send the item back. The refund starts when you complete the return.',
      noteLabel: 'Instructions for the customer (optional)',
    },
    reject: {
      label: 'Reject return',
      variant: 'danger',
      message: "The customer won't be refunded and can't request this return again.",
      noteLabel: 'Reason',
      noteRequired: true,
    },
    complete: {
      label: 'Complete and refund',
      variant: 'primary',
      message: 'Confirm that the item was received. This starts the refund and can\'t be undone.',
      noteLabel: 'Note (optional)',
    },
    refund: {
      label: 'Send refund again',
      variant: 'primary',
      message: 'The last refund for this return failed or was never sent. Send it again?',
    },
  },
}
