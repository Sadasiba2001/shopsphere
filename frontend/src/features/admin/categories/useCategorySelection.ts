import { useState } from 'react'

import type { AdminCategory } from '../../../types'

export function useCategorySelection(categories: AdminCategory[], rows: AdminCategory[]) {
  const [selectedIds, setSelectedIds] = useState<ReadonlySet<number>>(new Set())
  const selected = categories.filter((category) => selectedIds.has(category.id))
  const shownCount = rows.filter((row) => selectedIds.has(row.id)).length
  const allShownSelected = rows.length > 0 && shownCount === rows.length

  const toggle = (categoryId: number) =>
    setSelectedIds((current) => {
      const next = new Set(current)
      if (!next.delete(categoryId)) {
        next.add(categoryId)
      }
      return next
    })

  const toggleShown = () =>
    setSelectedIds((current) => {
      const next = new Set(current)
      rows.forEach((row) => (allShownSelected ? next.delete(row.id) : next.add(row.id)))
      return next
    })

  return {
    selected,
    hiddenCount: selected.length - shownCount,
    allShownSelected,
    someShownSelected: shownCount > 0 && !allShownSelected,
    isSelected: (categoryId: number) => selectedIds.has(categoryId),
    toggle,
    toggleShown,
    clear: () => setSelectedIds(new Set()),
  }
}
