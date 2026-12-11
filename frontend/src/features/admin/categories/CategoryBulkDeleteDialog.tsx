import { useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { deleteCategories } from '../../../services/adminCategoryService'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import type { AdminCategory } from '../../../types'
import { categoryPathLabel } from '../../../utils/categoryTree'
import { CategoryDeletionImpact } from './CategoryDeletionImpact'

interface CategoryBulkDeleteDialogProps {
  categories: AdminCategory[]
  onDeleted: (message: string) => void
  onClose: () => void
}

interface DeletionFailure {
  message: string
  details: string[]
}

export function CategoryBulkDeleteDialog({ categories, onDeleted, onClose }: CategoryBulkDeleteDialogProps) {
  const [submitting, setSubmitting] = useState(false)
  const [failure, setFailure] = useState<DeletionFailure | null>(null)
  const counted = categories.length === 1 ? '1 category' : `${categories.length} categories`

  const confirm = async () => {
    if (submitting) {
      return
    }
    setSubmitting(true)
    setFailure(null)
    try {
      onDeleted(await deleteCategories(categories.map((category) => category.id)))
    } catch (error) {
      const message = errorMessage(error)
      const details = fieldErrorsOf(error).categories ?? []
      setFailure({ message, details: details.filter((detail) => detail !== message) })
      setSubmitting(false)
    }
  }

  return (
    <ConfirmDialog
      title={`Delete ${counted}`}
      message={
        <div className="stack stack-sm">
          <p>These categories will be deleted permanently. This can't be undone.</p>
          <ul className="category-delete-list" aria-label="Categories to delete">
            {categories.map((category) => (
              <li key={category.id}>{categoryPathLabel(category)}</li>
            ))}
          </ul>
          <CategoryDeletionImpact categories={categories} />
        </div>
      }
      confirmLabel={`Delete ${counted}`}
      confirmVariant="danger"
      submitting={submitting}
      error={
        failure && (
          <>
            <p>{failure.message}</p>
            {failure.details.length > 0 && (
              <ul className="category-delete-list" aria-label="Why the categories can't be deleted">
                {failure.details.map((detail) => (
                  <li key={detail}>{detail}</li>
                ))}
              </ul>
            )}
          </>
        )
      }
      onConfirm={confirm}
      onCancel={onClose}
    />
  )
}
