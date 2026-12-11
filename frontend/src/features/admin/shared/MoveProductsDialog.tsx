import { useState, type FormEvent } from 'react'

import { CategoryOptions } from '../../../components/common/CategoryOptions'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Select } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { moveCategoryProducts } from '../../../services/adminCategoryService'
import { errorMessage } from '../../../services/api'
import { useCategoryOptions } from './useCategoryOptions'

const FORM_ID = 'move-products-form'

interface MoveProductsDialogProps {
  title: string
  message: string
  categoryId: number
  productIds?: number[]
  onMoved: (message: string) => void
  onClose: () => void
}

export function MoveProductsDialog({
  title,
  message,
  categoryId,
  productIds,
  onMoved,
  onClose,
}: MoveProductsDialogProps) {
  const { categories, categoriesError, categoriesLoading } = useCategoryOptions()
  const [targetId, setTargetId] = useState('')
  const [fieldError, setFieldError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const targets = categories.filter((option) => option.is_leaf && option.is_visible && option.id !== categoryId)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!targetId) {
      setFieldError('Choose a category.')
      return
    }
    setSaving(true)
    setFormError(null)
    try {
      onMoved(await moveCategoryProducts(categoryId, Number(targetId), productIds))
    } catch (error) {
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <Modal
      title={title}
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            {title}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <p>{message}</p>
        <Select
          label="New category"
          value={targetId}
          disabled={categoriesLoading}
          error={fieldError ?? categoriesError ?? undefined}
          helperText="Only active categories without subcategories can hold products."
          onChange={(event) => {
            setTargetId(event.target.value)
            setFieldError(undefined)
          }}
          required
        >
          <option value="">{categoriesLoading ? 'Loading categories…' : 'Choose a category'}</option>
          <CategoryOptions categories={targets} />
        </Select>
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
