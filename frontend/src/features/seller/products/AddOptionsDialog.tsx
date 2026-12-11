import { useState } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage } from '../../../services/api'
import { addProductOptions, type ProductResult } from '../../../services/sellerProductService'
import type { ManagedProduct } from '../../../types'
import { optionKey } from '../../../utils/productOptions'
import { draftProblem, draftRows, EMPTY_OPTION_DRAFT, optionInputs } from './optionDraft'
import { OptionEditor } from './OptionEditor'

interface AddOptionsDialogProps {
  product: ManagedProduct
  onAdded: (result: ProductResult) => void
  onClose: () => void
}

export function AddOptionsDialog({ product, onAdded, onClose }: AddOptionsDialogProps) {
  const [draft, setDraft] = useState(EMPTY_OPTION_DRAFT)
  const [problem, setProblem] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const existingKeys = product.variants.filter((option) => option.is_active).map(optionKey)

  const handleAdd = async () => {
    const rows = draftRows(draft, existingKeys)
    const draftError = draftProblem(rows)
    setProblem(draftError)
    setFormError(null)
    if (draftError) {
      return
    }
    setSaving(true)
    try {
      onAdded(await addProductOptions(product.id, optionInputs(rows)))
    } catch (failure) {
      setFormError(errorMessage(failure))
      setSaving(false)
    }
  }

  return (
    <Modal
      title="Add sizes and colours"
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button onClick={handleAdd} loading={saving}>
            Save options
          </Button>
        </>
      }
    >
      {!product.has_options && product.available_quantity > 0 && (
        <div className="form-field">
          <Alert tone="warning" title={`The current stock of ${product.available_quantity} will be set to 0`}>
            It isn't linked to a size or colour. Enter the stock for each option below instead.
          </Alert>
        </div>
      )}
      <OptionEditor
        draft={draft}
        onChange={(nextDraft) => {
          setDraft(nextDraft)
          setProblem(null)
        }}
        existingKeys={existingKeys}
        error={problem}
        disabled={saving}
      />
      {formError && <Alert tone="error">{formError}</Alert>}
    </Modal>
  )
}
