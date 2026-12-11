import { Fragment, useCallback, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { DetailRow } from '../../../components/common/DetailRow'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { getCategory, listCategories, type CategoryActionResult } from '../../../services/adminCategoryService'
import { listProducts } from '../../../services/adminProductService'
import type { AdminCategory, AdminProduct } from '../../../types'
import { holdsProducts, levelLabel, MAX_CATEGORY_LEVEL } from '../../../utils/categoryTree'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { ProductPrice } from '../../common/ProductPrice'
import { ActiveBadge } from '../../common/StatusBadges'
import { MoveProductsDialog } from '../shared/MoveProductsDialog'
import { CategoryDeleteDialog } from './CategoryDeleteDialog'
import { CategoryFormDialog } from './CategoryFormDialog'
import { toggleCopy, useCategoryToggle } from './useCategoryToggle'

const RECENT_PRODUCTS_LIMIT = 5
const MAX_SUBCATEGORIES = 100

const productColumns: TableColumn<AdminProduct>[] = [
  {
    key: 'name',
    header: 'Product',
    render: (product) => (
      <>
        <Link to={`/admin/products/${product.id}`} className="cell-primary">
          {product.name}
        </Link>
        <div className="cell-secondary">{product.shop.name}</div>
      </>
    ),
  },
  {
    key: 'price',
    header: 'Price',
    align: 'right',
    hideOn: 'mobile',
    render: (product) => <ProductPrice product={product} />,
  },
  {
    key: 'status',
    header: 'Status',
    render: (product) => <ActiveBadge active={product.is_active} />,
  },
]

const subcategoryColumns: TableColumn<AdminCategory>[] = [
  {
    key: 'name',
    header: 'Category',
    render: (category) => (
      <>
        <Link to={`/admin/categories/${category.id}`} className="cell-primary">
          {category.name}
        </Link>
        <div className="cell-secondary">{category.slug}</div>
      </>
    ),
  },
  { key: 'products', header: 'Products', align: 'right', render: (category) => category.product_count },
  { key: 'status', header: 'Status', render: (category) => <ActiveBadge active={category.is_active} /> },
]

interface SubcategoriesProps {
  categoryId: number
  blockedByProducts: boolean
  onAdd: () => void
}

function Subcategories({ categoryId, blockedByProducts, onAdd }: SubcategoriesProps) {
  const loadSubcategories = useCallback(
    () => listCategories({ parent: categoryId, pageSize: MAX_SUBCATEGORIES }),
    [categoryId],
  )
  const { data, error, loading, reload } = useAsync(loadSubcategories)

  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Subcategories{data ? ` (${data.count})` : ''}</h2>
        {!blockedByProducts && (
          <Button variant="secondary" onClick={onAdd}>
            Add subcategory
          </Button>
        )}
      </div>
      {loading && <PageLoader label="Loading subcategories" />}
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
        <Table
          caption="Subcategories"
          columns={subcategoryColumns}
          rows={data.results}
          rowKey={(category) => category.id}
          emptyMessage={
            blockedByProducts ? 'Move the products below to another category to add subcategories.' : 'No subcategories.'
          }
        />
      )}
    </section>
  )
}

function CategoryProducts({ categoryId }: { categoryId: number }) {
  const loadProducts = useCallback(
    () => listProducts({ category: categoryId, pageSize: RECENT_PRODUCTS_LIMIT }),
    [categoryId],
  )
  const { data, error, loading, reload } = useAsync(loadProducts)

  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Products{data ? ` (${data.count})` : ''}</h2>
        {data && data.count > 0 && <Link to={`/admin/products?category=${categoryId}`}>View all</Link>}
      </div>
      {loading && <PageLoader label="Loading products" />}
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
        <Table
          caption="Newest products in this category"
          columns={productColumns}
          rows={data.results}
          rowKey={(product) => product.id}
          emptyMessage="No products in this category yet."
        />
      )}
    </section>
  )
}

function CategoryDetail({ categoryId }: { categoryId: number }) {
  const loadCategory = useCallback(() => getCategory(categoryId), [categoryId])
  const { data: category, error, errorStatus, loading, reload } = useAsync(loadCategory)
  const navigate = useNavigate()
  const [dialog, setDialog] = useState<'edit' | 'add' | 'delete' | 'move' | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

  const handleSaved = (result: CategoryActionResult) => {
    setDialog(null)
    setFeedback(result.message)
    reload()
  }
  const toggle = useCategoryToggle(handleSaved)

  if (loading) {
    return <PageLoader label="Loading category" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Category not found"
        message={error ?? undefined}
        backTo="/admin/categories"
        backLabel="Back to categories"
      />
    )
  }

  if (error || !category) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this category."
        action={
          <Button variant="secondary" onClick={reload}>
            Try again
          </Button>
        }
      >
        {error}
      </Alert>
    )
  }

  const copy = toggleCopy(category)

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/categories">Categories</Link>
            {category.path.slice(0, -1).map((step) => (
              <Fragment key={step.id}>
                <span aria-hidden="true">/</span>
                <Link to={`/admin/categories/${step.id}`}>{step.name}</Link>
              </Fragment>
            ))}
            <span aria-hidden="true">/</span>
            <span aria-current="page">{category.name}</span>
          </>
        }
        title={category.name}
        badge={<ActiveBadge active={category.is_active} />}
        description={`Slug: ${category.slug}`}
        actions={
          <>
            <Button variant="secondary" onClick={() => setDialog('edit')}>
              Edit
            </Button>
            <Button variant={copy.variant} onClick={() => toggle.open(category)}>
              {copy.confirmLabel}
            </Button>
            <Button variant="danger" onClick={() => setDialog('delete')}>
              Delete
            </Button>
          </>
        }
      />

      {feedback && (
        <Alert tone="success" onDismiss={() => setFeedback(null)}>
          {feedback}
        </Alert>
      )}

      {category.is_active && !category.is_visible && (
        <Alert tone="info" title="Hidden by its parent">
          A category above this one is inactive, so sellers and customers can't see it.
        </Alert>
      )}

      <div className="grid content-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Details</h2>
            {holdsProducts(category) && (
              <Button variant="secondary" onClick={() => setDialog('move')}>
                Move products
              </Button>
            )}
          </div>
          <dl className="detail-list">
            <DetailRow label="Level">{levelLabel(category.level)}</DetailRow>
            <DetailRow label="Description">
              <span className="text-pre-wrap">{category.description || '—'}</span>
            </DetailRow>
            <DetailRow label="Created">{formatDateTime(category.created_at)}</DetailRow>
            <DetailRow label="Last updated">{formatDateTime(category.updated_at)}</DetailRow>
          </dl>
        </section>
        <div className="stack">
          {category.level < MAX_CATEGORY_LEVEL && (
            <Subcategories
              categoryId={category.id}
              blockedByProducts={holdsProducts(category)}
              onAdd={() => setDialog('add')}
            />
          )}
          <CategoryProducts categoryId={category.id} />
        </div>
      </div>

      {dialog === 'edit' && (
        <CategoryFormDialog category={category} onSaved={handleSaved} onClose={() => setDialog(null)} />
      )}

      {dialog === 'add' && (
        <CategoryFormDialog defaultParentId={category.id} onSaved={handleSaved} onClose={() => setDialog(null)} />
      )}

      {dialog === 'move' && (
        <MoveProductsDialog
          title="Move products"
          message={`All products in ${category.name}, including archived ones, will move to the category you choose.`}
          categoryId={category.id}
          onMoved={(message) => {
            setDialog(null)
            setFeedback(message)
            reload()
          }}
          onClose={() => setDialog(null)}
        />
      )}

      {dialog === 'delete' && (
        <CategoryDeleteDialog
          category={category}
          onDeleted={(message) => navigate('/admin/categories', { replace: true, state: { savedMessage: message } })}
          onDeactivate={() => {
            setDialog(null)
            toggle.open(category)
          }}
          onClose={() => setDialog(null)}
        />
      )}

      {toggle.target && (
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

export function CategoryDetailPage() {
  const { categoryId } = useParams()
  const id = parseId(categoryId)
  if (!id) {
    return <NotFound title="Category not found" backTo="/admin/categories" backLabel="Back to categories" />
  }
  return <CategoryDetail key={id} categoryId={id} />
}
