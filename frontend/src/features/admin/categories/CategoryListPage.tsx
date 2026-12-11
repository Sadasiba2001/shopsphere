import { useMemo, useState } from 'react'
import { useLocation } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { FilterMenu } from '../../../components/common/FilterMenu'
import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { RowActionsMenu } from '../../../components/common/RowActionsMenu'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listAllCategories, type CategoryActionResult } from '../../../services/adminCategoryService'
import type { AdminCategory } from '../../../types'
import {
  levelLabel,
  mainCategories,
  MAX_CATEGORY_LEVEL,
  sortCategoryTree,
  withAncestors,
} from '../../../utils/categoryTree'
import { formatDate } from '../../../utils/formatDate'
import { parseBoolean, parseId, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { CATEGORY_SORT_OPTIONS } from '../../common/sortOptions'
import { ActiveBadge } from '../../common/StatusBadges'
import { CategoryBulkDeleteDialog } from './CategoryBulkDeleteDialog'
import { CategoryDeleteDialog } from './CategoryDeleteDialog'
import { CategoryFormDialog } from './CategoryFormDialog'
import { CategorySelectionBar } from './CategorySelectionBar'
import { CategoryTreeCell } from './CategoryTreeCell'
import { SelectionCheckbox } from './SelectionCheckbox'
import { useCategorySelection } from './useCategorySelection'
import { toggleCopy, useCategoryToggle } from './useCategoryToggle'

const PAGE_SIZE = 20
const LEVELS = [1, 2, 3]
const FILTER_KEYS = ['search', 'level']

const STATUS_TABS: { value: boolean | undefined; label: string }[] = [
  { value: undefined, label: 'All' },
  { value: true, label: 'Active' },
  { value: false, label: 'Inactive' },
]

interface CategoryFormState {
  category?: AdminCategory
  parentId?: number
}

export function CategoryListPage() {
  const location = useLocation()
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const isActive = parseBoolean(searchParams.get('is_active'))
  const search = parseText(searchParams.get('search'))
  const level = parseId(searchParams.get('level'))
  const ordering = parseOrdering(searchParams.get('ordering'), CATEGORY_SORT_OPTIONS)
  const hasFormFilters = search !== undefined || level !== undefined
  const filtering = hasFormFilters || isActive !== undefined

  const { data, error, loading, reload } = useAsync(listAllCategories)

  const [form, setForm] = useState<CategoryFormState | null>(null)
  const [deleting, setDeleting] = useState<AdminCategory | null>(null)
  const [expandedIds, setExpandedIds] = useState<ReadonlySet<number>>(new Set())
  const [bulkDeleting, setBulkDeleting] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(
    (location.state as { savedMessage?: string } | null)?.savedMessage ?? null,
  )

  const matching = useMemo(() => {
    const text = search?.toLowerCase()
    const categories = data ?? []
    return withAncestors(
      ordering ? sortCategoryTree(categories, ordering) : categories,
      (category) =>
        (isActive === undefined || category.is_active === isActive) &&
        (level === undefined || category.level === level) &&
        (!text || category.name.toLowerCase().includes(text) || category.slug.includes(text)),
    )
  }, [data, isActive, level, ordering, search])
  const parentIds = new Set(matching.flatMap((category) => category.parent ?? []))
  const allExpanded = [...parentIds].every((id) => expandedIds.has(id))
  const isExpanded = (categoryId: number) => filtering || expandedIds.has(categoryId)

  const mains = mainCategories(matching)
  const currentPage = Math.min(page, Math.max(1, Math.ceil(mains.length / PAGE_SIZE)))
  const pageIds = new Set(mains.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE).map((main) => main.id))
  const rows = matching.filter(
    (category) =>
      pageIds.has(category.path[0].id) && category.path.slice(0, -1).every((ancestor) => isExpanded(ancestor.id)),
  )

  const selection = useCategorySelection(data ?? [], rows)

  const toggleExpanded = (categoryId: number) =>
    setExpandedIds((current) => {
      const next = new Set(current)
      if (!next.delete(categoryId)) {
        next.add(categoryId)
      }
      return next
    })

  const handleSaved = (result: CategoryActionResult) => {
    setForm(null)
    setFeedback(result.message)
    setExpandedIds((current) => new Set([...current, ...result.category.path.slice(0, -1).map((step) => step.id)]))
    reload()
  }
  const toggle = useCategoryToggle(handleSaved)

  const handleDeleted = (message: string) => {
    setDeleting(null)
    setBulkDeleting(false)
    setFeedback(message)
    reload()
  }

  const columns: TableColumn<AdminCategory>[] = [
    {
      key: 'select',
      header: (
        <SelectionCheckbox
          label="Select all displayed categories"
          checked={selection.allShownSelected}
          indeterminate={selection.someShownSelected}
          onChange={selection.toggleShown}
        />
      ),
      render: (category) => (
        <SelectionCheckbox
          label={`Select ${category.name}`}
          checked={selection.isSelected(category.id)}
          onChange={() => selection.toggle(category.id)}
        />
      ),
    },
    {
      key: 'name',
      header: 'Category',
      render: (category) => (
        <CategoryTreeCell
          category={category}
          expanded={isExpanded(category.id)}
          onToggle={!filtering && parentIds.has(category.id) ? () => toggleExpanded(category.id) : undefined}
        />
      ),
    },
    {
      key: 'level',
      header: 'Level',
      hideOn: 'tablet',
      render: (category) => levelLabel(category.level),
    },
    {
      key: 'products',
      header: 'Products',
      render: (category) => (
        <>
          <div>{category.available_product_count} available</div>
          {category.product_count !== category.available_product_count && (
            <div className="cell-secondary">{category.product_count} total</div>
          )}
        </>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (category) => (
        <>
          <ActiveBadge active={category.is_active} />
          {category.is_active && !category.is_visible && <div className="cell-secondary">Hidden by its parent</div>}
        </>
      ),
    },
    {
      key: 'updated',
      header: 'Updated',
      hideOn: 'mobile',
      render: (category) => formatDate(category.updated_at),
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (category) => (
        <RowActionsMenu
          label={`Actions for ${category.name}`}
          actions={[
            { label: 'Edit', icon: 'edit', onSelect: () => setForm({ category }) },
            ...(category.level < MAX_CATEGORY_LEVEL
              ? [{ label: 'Add subcategory', icon: 'plus' as const, onSelect: () => setForm({ parentId: category.id }) }]
              : []),
            category.is_active
              ? { label: 'Deactivate', icon: 'ban', tone: 'danger', onSelect: () => toggle.open(category) }
              : { label: 'Activate', icon: 'checkCircle', tone: 'success', onSelect: () => toggle.open(category) },
            { label: 'Delete', icon: 'trash', tone: 'danger', onSelect: () => setDeleting(category) },
          ]}
        />
      ),
    },
  ]

  const copy = toggle.target ? toggleCopy(toggle.target) : null

  return (
    <div>
      <PageHeader
        title="Categories"
        actions={
          <>
            <FilterMenu label="Filter categories" filterKeys={FILTER_KEYS}>
              <Input
                label="Search"
                name="search"
                type="search"
                defaultValue={search ?? ''}
                placeholder="Name or slug"
                maxLength={100}
              />
              <Select label="Level" name="level" defaultValue={level ?? ''}>
                <option value="">All levels</option>
                {LEVELS.map((option) => (
                  <option key={option} value={option}>
                    {levelLabel(option)}
                  </option>
                ))}
              </Select>
            </FilterMenu>
            <SortMenu label="Sort categories" options={CATEGORY_SORT_OPTIONS} />
            <Button onClick={() => setForm({})}>
              <Icon name="plus" size={18} />
              New category
            </Button>
          </>
        }
      />

      <div className="tabs page-tabs" role="tablist" aria-label="Filter categories by status">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab.label}
            type="button"
            role="tab"
            className="tab"
            aria-selected={isActive === tab.value}
            onClick={() => updateParams({ is_active: tab.value })}
          >
            {tab.label}
          </button>
        ))}
      </div>


      {feedback && (
        <div className="filter-chips">
          <Alert tone="success" onDismiss={() => setFeedback(null)}>
            {feedback}
          </Alert>
        </div>
      )}

      {loading && <PageLoader label="Loading categories" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the categories."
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
        <>
          {!filtering && parentIds.size > 0 && (
            <div className="category-tree-actions">
              <Button variant="secondary" onClick={() => setExpandedIds(allExpanded ? new Set() : parentIds)}>
                {allExpanded ? 'Collapse all' : 'Expand all'}
              </Button>
            </div>
          )}
          {selection.selected.length > 0 && (
            <CategorySelectionBar
              count={selection.selected.length}
              hiddenCount={selection.hiddenCount}
              onDelete={() => setBulkDeleting(true)}
              onClear={selection.clear}
            />
          )}
          <Table
            caption="Categories"
            columns={columns}
            rows={rows}
            rowKey={(category) => category.id}
            emptyMessage={
              filtering
                ? 'No categories match these filters.'
                : 'No categories yet. Create one so sellers can list products.'
            }
          />
          <Pagination
            page={currentPage}
            pageSize={PAGE_SIZE}
            count={mains.length}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}

      {form && (
        <CategoryFormDialog
          category={form.category}
          defaultParentId={form.parentId}
          onSaved={handleSaved}
          onClose={() => setForm(null)}
        />
      )}

      {deleting && (
        <CategoryDeleteDialog
          category={deleting}
          onDeleted={handleDeleted}
          onDeactivate={() => {
            toggle.open(deleting)
            setDeleting(null)
          }}
          onClose={() => setDeleting(null)}
        />
      )}

      {bulkDeleting && (
        <CategoryBulkDeleteDialog
          categories={selection.selected}
          onDeleted={(message) => {
            selection.clear()
            handleDeleted(message)
          }}
          onClose={() => setBulkDeleting(false)}
        />
      )}

      {toggle.target && copy && (
        <ConfirmDialog
          title={copy.title}
          message={copy.message}
          confirmLabel={copy.confirmLabel}
          confirmVariant={copy.variant}
          submitting={toggle.submitting}
          error={toggle.error}
          onConfirm={toggle.confirm}
          onCancel={toggle.close}
        />
      )}
    </div>
  )
}
