import { useState } from 'react'

import { errorMessage } from '../../../services/api'
import { updateCategory, type CategoryActionResult } from '../../../services/adminCategoryService'
import type { AdminCategory } from '../../../types'

export function useCategoryToggle(onToggled: (result: CategoryActionResult) => void) {
  const [target, setTarget] = useState<AdminCategory | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const open = (category: AdminCategory) => {
    setError(null)
    setTarget(category)
  }

  const close = () => {
    if (!submitting) {
      setTarget(null)
    }
  }

  const confirm = async () => {
    if (!target) {
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const result = await updateCategory(target.id, { is_active: !target.is_active })
      setTarget(null)
      onToggled(result)
    } catch (toggleError) {
      setError(errorMessage(toggleError))
    } finally {
      setSubmitting(false)
    }
  }

  return { target, submitting, error, open, close, confirm }
}

export function toggleCopy(category: AdminCategory) {
  return category.is_active
    ? {
        title: 'Deactivate category',
        confirmLabel: 'Deactivate category',
        variant: 'danger' as const,
        message: `Sellers won't be able to choose ${category.name}, and its products will be hidden from customers until you activate it again.${
          category.is_leaf ? '' : ' This also applies to all of its subcategories.'
        }`,
      }
    : {
        title: 'Activate category',
        confirmLabel: 'Activate category',
        variant: 'success' as const,
        message: `${category.name} will be available to sellers again, and its active products will be visible to customers, as long as the categories above it are active.`,
      }
}
