import { useState, type FormEvent } from 'react'

import { CategoryOptions } from '../../../components/common/CategoryOptions'
import { DetailRow } from '../../../components/common/DetailRow'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { createCategory, updateCategory, type CategoryActionResult } from '../../../services/adminCategoryService'
import type { AdminCategory, CategoryInput } from '../../../types'
import {
  adminCategoryLabel,
  categoryPathLabel,
  holdsProducts,
  levelLabel,
  parentOptions,
  pathLabel,
  slugPreview,
} from '../../../utils/categoryTree'
import { useCategoryOptions } from '../shared/useCategoryOptions'

const NAME_MAX_LENGTH = 100
const DESCRIPTION_MAX_LENGTH = 2000
const FORM_ID = 'category-form'

interface CategoryErrors {
  name?: string
  description?: string
  parent?: string
}

interface CategoryFormDialogProps {
  category?: AdminCategory
  defaultParentId?: number
  onSaved: (result: CategoryActionResult) => void
  onClose: () => void
}

function parentLabel(category: AdminCategory): string {
  return holdsProducts(category) ? `${adminCategoryLabel(category)} — has products` : adminCategoryLabel(category)
}

export function CategoryFormDialog({ category, defaultParentId, onSaved, onClose }: CategoryFormDialogProps) {
  const { categories, categoriesError, categoriesLoading } = useCategoryOptions()
  const [name, setName] = useState(category?.name ?? '')
  const [description, setDescription] = useState(category?.description ?? '')
  const [isActive, setIsActive] = useState(category?.is_active ?? true)
  const [parentId, setParentId] = useState<number | null>(category ? category.parent : (defaultParentId ?? null))
  const [errors, setErrors] = useState<CategoryErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const changes: CategoryInput = {}
  if (!category || name.trim() !== category.name) {
    changes.name = name.trim()
  }
  if (!category || description.trim() !== category.description) {
    changes.description = description.trim()
  }
  if (!category || isActive !== category.is_active) {
    changes.is_active = isActive
  }
  if (!category || parentId !== category.parent) {
    changes.parent = parentId
  }
  const hasChanges = Object.keys(changes).length > 0
  const parent = categories.find((option) => option.id === parentId)
  const previewPath = [...(parent?.path.map((step) => step.name) ?? []), name.trim() || 'New category']

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors: CategoryErrors = {}
    if (!name.trim()) {
      validationErrors.name = 'Enter a category name.'
    } else if (name.trim().length > NAME_MAX_LENGTH) {
      validationErrors.name = `Keep the name under ${NAME_MAX_LENGTH} characters.`
    }
    if (description.trim().length > DESCRIPTION_MAX_LENGTH) {
      validationErrors.description = `Keep the description under ${DESCRIPTION_MAX_LENGTH} characters.`
    }
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0 || !hasChanges) {
      return
    }
    setSaving(true)
    try {
      const result = category ? await updateCategory(category.id, changes) : await createCategory(changes)
      onSaved(result)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({
        name: fieldErrors.name?.[0],
        description: fieldErrors.description?.[0],
        parent: fieldErrors.parent?.[0],
      })
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <Modal
      title={category ? 'Edit category' : 'New category'}
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving} disabled={!hasChanges}>
            {category ? 'Save changes' : 'Create category'}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <Input
          label="Name"
          value={name}
          onChange={(event) => {
            setName(event.target.value)
            setErrors((current) => ({ ...current, name: undefined }))
          }}
          error={errors.name}
          maxLength={NAME_MAX_LENGTH}
          helperText="Must be unique under the same parent."
          autoFocus
          required
        />
        <Select
          label="Parent category"
          value={parentId ?? ''}
          disabled={categoriesLoading || categoriesError !== null}
          onChange={(event) => {
            setParentId(event.target.value ? Number(event.target.value) : null)
            setErrors((current) => ({ ...current, parent: undefined }))
          }}
          error={errors.parent ?? categoriesError ?? undefined}
          helperText="A category that has products can't get subcategories until its products are moved."
        >
          <option value="">{categoriesLoading ? 'Loading categories…' : 'None (main category)'}</option>
          <CategoryOptions
            categories={parentOptions(categories, category)}
            label={parentLabel}
            isDisabled={holdsProducts}
          />
        </Select>
        <TextArea
          label="Description"
          value={description}
          rows={3}
          onChange={(event) => {
            setDescription(event.target.value)
            setErrors((current) => ({ ...current, description: undefined }))
          }}
          error={errors.description}
          maxLength={DESCRIPTION_MAX_LENGTH}
          helperText={`Optional. ${description.length}/${DESCRIPTION_MAX_LENGTH} characters`}
        />
        <label className="checkbox-field">
          <input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} />
          <span>
            Active
            <span className="helper-text checkbox-help">
              An inactive category is hidden from sellers and customers, together with everything under it.
            </span>
          </span>
        </label>
        <dl className="detail-list category-preview" aria-label="Hierarchy preview">
          {category && <DetailRow label="Current position">{categoryPathLabel(category)}</DetailRow>}
          <DetailRow label={category ? 'New position' : 'Position'}>{pathLabel(previewPath)}</DetailRow>
          <DetailRow label="Level">{levelLabel(previewPath.length)}</DetailRow>
          <DetailRow label="URL slug">
            {category ? `${category.slug} (stays the same)` : slugPreview(name)}
            {!category && <div className="cell-secondary">A number is added if it is already in use.</div>}
          </DetailRow>
        </dl>
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
