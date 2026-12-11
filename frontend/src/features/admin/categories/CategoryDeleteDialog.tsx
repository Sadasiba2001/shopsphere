import { useCallback, useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Modal } from '../../../components/ui/Modal'
import { useAsync } from '../../../hooks/useAsync'
import { deleteCategory, getCategory } from '../../../services/adminCategoryService'
import { errorMessage } from '../../../services/api'
import type { AdminCategory } from '../../../types'
import { CategoryDeletionImpact } from './CategoryDeletionImpact'

interface CategoryDeleteDialogProps {
  category: AdminCategory
  onDeleted: (message: string) => void
  onDeactivate: () => void
  onClose: () => void
}

export function CategoryDeleteDialog({ category, onDeleted, onDeactivate, onClose }: CategoryDeleteDialogProps) {
  const loadCategory = useCallback(() => getCategory(category.id), [category.id])
  const { data, error, loading, reload } = useAsync(loadCategory)
  const [submitting, setSubmitting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const confirm = async () => {
    if (submitting) {
      return
    }
    setSubmitting(true)
    setDeleteError(null)
    try {
      onDeleted(await deleteCategory(category.id))
    } catch (failure) {
      setDeleteError(errorMessage(failure))
      setSubmitting(false)
    }
  }

  if (data && data.deletion_blockers.length === 0) {
    return (
      <ConfirmDialog
        title="Delete category"
        message={
          <div className="stack stack-sm">
            <p>{category.name} will be deleted permanently. This can't be undone.</p>
            <CategoryDeletionImpact categories={[data]} />
          </div>
        }
        confirmLabel="Delete category"
        confirmVariant="danger"
        submitting={submitting}
        error={deleteError}
        onConfirm={confirm}
        onCancel={onClose}
      />
    )
  }

  return (
    <Modal
      title={data ? `${category.name} can't be deleted` : 'Delete category'}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
          {data?.is_active && (
            <Button variant="danger" onClick={onDeactivate}>
              Deactivate instead
            </Button>
          )}
        </>
      }
    >
      {loading && <PageLoader label="Checking category" />}
      {error && (
        <Alert
          tone="error"
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      )}
      {data && (
        <ul>
          {data.deletion_blockers.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )}
    </Modal>
  )
}
