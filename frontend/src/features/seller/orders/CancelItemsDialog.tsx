import { useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import type { OrderItem } from '../../../types'
import { orderItemName } from '../../../utils/productOptions'
import { CANCEL_REASON_MAX_LENGTH } from '../../common/orderStatus'

interface CancelItemsDialogProps {
  items: OrderItem[]
  submitting: boolean
  error: string | null
  onConfirm: (itemIds: number[], reason: string) => void
  onClose: () => void
}

export function CancelItemsDialog({ items, submitting, error, onConfirm, onClose }: CancelItemsDialogProps) {
  const [selectedIds, setSelectedIds] = useState(() => items.map((item) => item.id))
  const [selectionError, setSelectionError] = useState<string | null>(null)

  const toggle = (itemId: number) => {
    setSelectionError(null)
    setSelectedIds((current) =>
      current.includes(itemId) ? current.filter((id) => id !== itemId) : [...current, itemId],
    )
  }

  const handleConfirm = (reason: string) => {
    if (selectedIds.length === 0) {
      setSelectionError('Choose at least one item to cancel.')
      return
    }
    onConfirm(selectedIds, reason)
  }

  return (
    <ConfirmDialog
      title="Cancel items"
      message={
        <div className="stack stack-sm">
          <p>The stock is returned and the customer is refunded if they've already paid. This can't be undone.</p>
          <fieldset className="address-options">
            <legend className="form-label">Items to cancel</legend>
            {items.map((item) => (
              <label key={item.id} className="checkbox-field">
                <input type="checkbox" checked={selectedIds.includes(item.id)} onChange={() => toggle(item.id)} />
                {item.quantity} × {orderItemName(item)}
              </label>
            ))}
          </fieldset>
        </div>
      }
      confirmLabel="Cancel items"
      confirmVariant="danger"
      dismissLabel="Keep items"
      reasonField={{
        label: 'Reason',
        placeholder: 'For example: out of stock',
        maxLength: CANCEL_REASON_MAX_LENGTH,
        requiredMessage: 'Enter a reason. The customer will see it.',
      }}
      submitting={submitting}
      error={selectionError ?? error}
      onConfirm={handleConfirm}
      onCancel={() => !submitting && onClose()}
    />
  )
}
