import { useState } from 'react'

import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import type { ReturnActionInput } from '../../services/returnService'
import type { ReturnAction } from '../../types'
import type { ReturnActionConfig } from './returnScopes'
import { RETURN_NOTE_MAX_LENGTH } from './returnStatus'

const RESTOCK_OPTIONS = [
  { label: 'Yes, add it back to stock', value: true },
  { label: "No, it can't be sold again", value: false },
]

interface ReturnActionDialogProps {
  action: ReturnAction
  config: ReturnActionConfig
  submitting: boolean
  error: string | null
  onConfirm: (input?: ReturnActionInput) => void
  onClose: () => void
}

export function ReturnActionDialog({ action, config, submitting, error, onConfirm, onClose }: ReturnActionDialogProps) {
  const [restock, setRestock] = useState<boolean | null>(null)
  const [restockError, setRestockError] = useState<string | null>(null)
  const asksRestock = action === 'complete'

  const handleConfirm = (note: string) => {
    if (asksRestock && restock === null) {
      setRestockError('Choose whether the item can be sold again.')
      return
    }
    const input: ReturnActionInput = {
      ...(config.noteLabel ? { note } : {}),
      ...(asksRestock && restock !== null ? { restock } : {}),
    }
    onConfirm(Object.keys(input).length > 0 ? input : undefined)
  }

  return (
    <ConfirmDialog
      title={config.label}
      message={
        <div className="stack stack-sm">
          <p>{config.message}</p>
          {asksRestock && (
            <fieldset className="address-options">
              <legend className="form-label">Can the item be sold again?</legend>
              {RESTOCK_OPTIONS.map((option) => (
                <label key={option.label} className="checkbox-field">
                  <input
                    type="radio"
                    name="restock"
                    checked={restock === option.value}
                    onChange={() => {
                      setRestock(option.value)
                      setRestockError(null)
                    }}
                  />
                  {option.label}
                </label>
              ))}
            </fieldset>
          )}
        </div>
      }
      confirmLabel={config.label}
      confirmVariant={config.variant}
      dismissLabel="Go back"
      reasonField={
        config.noteLabel
          ? {
              label: config.noteLabel,
              maxLength: RETURN_NOTE_MAX_LENGTH,
              optional: !config.noteRequired,
              requiredMessage: 'Enter a reason. The customer will see it.',
            }
          : undefined
      }
      submitting={submitting}
      error={restockError ?? error}
      onConfirm={handleConfirm}
      onCancel={() => !submitting && onClose()}
    />
  )
}
