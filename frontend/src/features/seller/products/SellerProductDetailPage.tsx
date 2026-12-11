import { useCallback, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { DetailRow } from '../../../components/common/DetailRow'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { errorMessage } from '../../../services/api'
import {
  getMyProduct,
  removeMyProduct,
  restoreMyProduct,
  setMyProductActive,
  type ProductResult,
} from '../../../services/sellerProductService'
import type { ManagedProduct, Shop } from '../../../types'
import { productCategoryLabel } from '../../../utils/categoryTree'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { ProductForm } from './ProductForm'
import { ProductImageManager } from './ProductImageManager'
import { ProductOptionsCard } from './ProductOptionsCard'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

function display(value: string | null | undefined): string {
  return value && value.trim() ? value : '—'
}

type ProductAction = 'toggle' | 'remove' | 'restore'

interface ActionDialog {
  label: string
  message: string
  variant: 'success' | 'danger'
}

function actionDialog(action: ProductAction, product: ManagedProduct): ActionDialog {
  switch (action) {
    case 'remove':
      return {
        label: 'Delete product',
        message: `${product.name} will be removed from your shop. If it has orders or stock history it is archived instead, and you can restore it later.`,
        variant: 'danger',
      }
    case 'restore':
      return {
        label: 'Restore product',
        message: `${product.name} will return to your products as inactive. Activate it when you want to sell it again.`,
        variant: 'success',
      }
    case 'toggle':
      return product.is_active
        ? {
            label: 'Deactivate product',
            message: `${product.name} will be hidden from customers until you activate it again.`,
            variant: 'danger',
          }
        : {
            label: 'Activate product',
            message: `${product.name} will be visible to customers again.`,
            variant: 'success',
          }
  }
}

interface ProductActionsProps {
  product: ManagedProduct
  canManage: boolean
  canRestore: boolean
  onEdit: () => void
  onAction: (action: ProductAction) => void
}

function ProductActions({ product, canManage, canRestore, onEdit, onAction }: ProductActionsProps) {
  if (canRestore) {
    return (
      <Button variant="success" onClick={() => onAction('restore')}>
        Restore product
      </Button>
    )
  }
  if (!canManage) {
    return null
  }
  return (
    <>
      <Button variant="secondary" onClick={onEdit}>
        Edit details
      </Button>
      <Button variant={product.is_active ? 'secondary' : 'success'} onClick={() => onAction('toggle')}>
        {product.is_active ? 'Deactivate' : 'Activate'}
      </Button>
      <Button variant="danger" onClick={() => onAction('remove')}>
        Delete
      </Button>
    </>
  )
}

function ProductDetail({ productId, shop }: { productId: number; shop: Shop }) {
  const location = useLocation()
  const navigate = useNavigate()
  const initialState = location.state as { notice?: string; noticeTone?: Feedback['tone'] } | null
  const loadProduct = useCallback(() => getMyProduct(productId), [productId])
  const { data: product, error, errorStatus, loading, reload, setData } = useAsync(loadProduct)
  const [editing, setEditing] = useState(false)
  const [pendingAction, setPendingAction] = useState<ProductAction | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(
    initialState?.notice ? { tone: initialState.noticeTone ?? 'success', message: initialState.notice } : null,
  )

  if (loading) {
    return <PageLoader label="Loading product" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Product not found"
        message={error ?? undefined}
        backTo="/seller/products"
        backLabel="Back to products"
      />
    )
  }

  if (error || !product) {
    return (
      <LoadError title="We couldn't load this product." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const archived = product.archived_at !== null
  const canManage = shop.can_sell && !archived
  const dialog = pendingAction ? actionDialog(pendingAction, product) : null

  const handleSaved = (result: ProductResult) => {
    setData(result.product)
    setEditing(false)
    setFeedback({ tone: 'success', message: result.message })
  }

  const handleImagesChanged = async (message: string) => {
    try {
      setData(await getMyProduct(product.id))
      setFeedback({ tone: 'success', message })
    } catch (refreshError) {
      setFeedback({ tone: 'error', message: `${message} ${errorMessage(refreshError)}` })
    }
  }

  const openAction = (action: ProductAction) => {
    setActionError(null)
    setPendingAction(action)
  }

  const removeProduct = async () => {
    const { result, message } = await removeMyProduct(product.id)
    if (result === 'DELETED') {
      navigate('/seller/products', { replace: true, state: { notice: message } })
      return
    }
    setData(await getMyProduct(product.id))
    setFeedback({ tone: 'success', message })
  }

  const confirmAction = async () => {
    setSubmitting(true)
    setActionError(null)
    try {
      if (pendingAction === 'remove') {
        await removeProduct()
      } else if (pendingAction === 'restore') {
        handleSaved(await restoreMyProduct(product.id))
      } else {
        handleSaved(await setMyProductActive(product.id, !product.is_active))
      }
      setPendingAction(null)
    } catch (failure) {
      setActionError(errorMessage(failure))
    } finally {
      setSubmitting(false)
    }
  }

  const imageManager = <ProductImageManager product={product} canManage={canManage} onChanged={handleImagesChanged} />

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/seller/products">Products</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{product.name}</span>
          </>
        }
        title={product.name}
        badge={<ProductStatusBadge product={product} />}
        description={`SKU ${product.sku}`}
        actions={
          <ProductActions
            product={product}
            canManage={canManage && !editing}
            canRestore={archived && shop.can_sell}
            onEdit={() => setEditing(true)}
            onAction={openAction}
          />
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <SellingLockedNotice shop={shop} />

      {archived && (
        <Alert tone="warning" title={`Archived on ${formatDateTime(product.archived_at)}`}>
          Customers can't see this product and it can't be edited. Past orders still show it.
        </Alert>
      )}

      {!product.is_active && !archived && (
        <Alert tone="info" title="Hidden from customers">
          This product is inactive. Activate it when you're ready for customers to see and buy it.
        </Alert>
      )}

      {editing ? (
        <>
          <section className="card form-card">
            <div className="card-header">
              <h2 className="card-title">Edit product</h2>
            </div>
            <ProductForm product={product} onSaved={handleSaved} onCancel={() => setEditing(false)} />
          </section>
          {imageManager}
        </>
      ) : (
        <div className="grid content-grid">
          <div className="stack">
            <section className="card">
              <div className="card-header">
                <h2 className="card-title">Stock</h2>
                <StockBadge quantity={product.available_quantity} />
              </div>
              <div className="action-row">
                <p>
                  Available <strong>{product.available_quantity}</strong>
                </p>
                {!product.has_options && (
                  <Link to={`/seller/inventory/${product.id}`} className="btn btn-secondary">
                    Manage stock
                  </Link>
                )}
              </div>
            </section>
            <ProductOptionsCard product={product} canManage={canManage} onChanged={handleSaved} />
            <section className="card">
              <div className="card-header">
                <h2 className="card-title">Product details</h2>
              </div>
              <dl className="detail-list">
                <DetailRow label="Category">{productCategoryLabel(product.category)}</DetailRow>
                <DetailRow label="Brand">{display(product.brand)}</DetailRow>
                <DetailRow label="Price">{formatCurrency(product.price)}</DetailRow>
                <DetailRow label="Discount price">{formatCurrency(product.discount_price)}</DetailRow>
                <DetailRow label="Selling price">{formatCurrency(product.effective_price)}</DetailRow>
                <DetailRow label="Short description">{display(product.short_description)}</DetailRow>
                <DetailRow label="Description">
                  <span className="text-pre-wrap">{display(product.description)}</span>
                </DetailRow>
                <DetailRow label="Created">{formatDateTime(product.created_at)}</DetailRow>
                <DetailRow label="Last updated">{formatDateTime(product.updated_at)}</DetailRow>
              </dl>
            </section>
          </div>
          {imageManager}
        </div>
      )}

      {dialog && (
        <ConfirmDialog
          title={dialog.label}
          message={dialog.message}
          confirmLabel={dialog.label}
          confirmVariant={dialog.variant}
          submitting={submitting}
          error={actionError}
          onConfirm={confirmAction}
          onCancel={() => {
            if (!submitting) {
              setPendingAction(null)
            }
          }}
        />
      )}
    </div>
  )
}

export function SellerProductDetailPage() {
  const { productId } = useParams()
  const id = parseId(productId)
  if (!id) {
    return <NotFound title="Product not found" backTo="/seller/products" backLabel="Back to products" />
  }
  return <ShopRequired>{(shop) => <ProductDetail key={id} productId={id} shop={shop} />}</ShopRequired>
}
