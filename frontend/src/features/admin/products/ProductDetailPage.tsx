import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { DetailRow } from '../../../components/common/DetailRow'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { activateProduct, deactivateProduct, getProduct } from '../../../services/adminProductService'
import { errorMessage } from '../../../services/api'
import { categoryPathLabel, UNASSIGNED_LABEL } from '../../../utils/categoryTree'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { formatDimensions } from '../../../utils/imageFile'
import { parseId } from '../../../utils/queryParams'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'
import { MoveProductsDialog } from '../shared/MoveProductsDialog'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

function display(value: string | null | undefined): string {
  return value && value.trim() ? value : '—'
}

function ProductDetail({ productId }: { productId: number }) {
  const loadProduct = useCallback(() => getProduct(productId), [productId])
  const { data: product, error, errorStatus, loading, reload, setData } = useAsync(loadProduct)
  const [confirming, setConfirming] = useState(false)
  const [changingCategory, setChangingCategory] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  if (loading) {
    return <PageLoader label="Loading product" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Product not found"
        message={error ?? undefined}
        backTo="/admin/products"
        backLabel="Back to products"
      />
    )
  }

  if (error || !product) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this product."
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

  const toggleActive = async () => {
    setSubmitting(true)
    setActionError(null)
    try {
      const result = product.is_active ? await deactivateProduct(product.id) : await activateProduct(product.id)
      setData(result.product)
      setFeedback({ tone: 'success', message: result.message })
      setConfirming(false)
    } catch (actionFailure) {
      setActionError(errorMessage(actionFailure))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/products">Products</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{product.name}</span>
          </>
        }
        title={product.name}
        badge={<ProductStatusBadge product={product} />}
        description={`SKU ${product.sku} · ${product.slug}`}
        actions={
          !product.archived_at && (
            <Button
              variant={product.is_active ? 'danger' : 'success'}
              onClick={() => {
                setActionError(null)
                setConfirming(true)
              }}
            >
              {product.is_active ? 'Deactivate product' : 'Activate product'}
            </Button>
          )
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {!product.is_active && (
        <Alert tone="info" title="Hidden from customers">
          {product.archived_at
            ? `The seller archived this product on ${formatDateTime(product.archived_at)}. Only the seller can restore it.`
            : "This product is inactive, so customers can't see or buy it."}
        </Alert>
      )}

      <div className="grid content-grid">
        <div className="stack">
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Product details</h2>
              {product.category && (
                <Button variant="secondary" onClick={() => setChangingCategory(true)}>
                  Change category
                </Button>
              )}
            </div>
            <dl className="detail-list">
              <DetailRow label="Brand">{display(product.brand)}</DetailRow>
              <DetailRow label="Category">
                {product.category ? (
                  <Link to={`/admin/categories/${product.category.id}`}>{categoryPathLabel(product.category)}</Link>
                ) : (
                  UNASSIGNED_LABEL
                )}
              </DetailRow>
              <DetailRow label="Shop">
                <Link to={`/admin/shops/${product.shop.id}`}>{product.shop.name}</Link>
              </DetailRow>
              <DetailRow label="Price">{formatCurrency(product.price)}</DetailRow>
              <DetailRow label="Discount price">{formatCurrency(product.discount_price)}</DetailRow>
              <DetailRow label="Selling price">{formatCurrency(product.effective_price)}</DetailRow>
              <DetailRow label="Short description">{display(product.short_description)}</DetailRow>
              <DetailRow label="Description">
                <span className="text-pre-wrap">{display(product.description)}</span>
              </DetailRow>
            </dl>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Images</h2>
              <span className="text-muted">{product.images.length}</span>
            </div>
            {product.images.length === 0 ? (
              <p className="text-muted">The seller hasn't uploaded any images.</p>
            ) : (
              <div className="image-gallery">
                {product.images.map((image) => (
                  <figure key={image.id}>
                    <a href={image.image} target="_blank" rel="noreferrer">
                      <img src={image.thumbnail} alt={image.alt_text || product.name} loading="lazy" />
                    </a>
                    <figcaption>
                      {image.is_primary && <strong>Main image</strong>}
                      <span>{formatDimensions(image.width, image.height)}</span>
                    </figcaption>
                  </figure>
                ))}
              </div>
            )}
          </section>
        </div>

        <div className="stack">
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Inventory</h2>
              <StockBadge quantity={product.available_quantity} />
            </div>
            <dl className="detail-list">
              <DetailRow label="Available">{product.available_quantity}</DetailRow>
              {product.variants.map((option) => (
                <DetailRow key={option.id} label={option.label}>
                  <Link to={`/admin/inventory/${product.id}/options/${option.id}`}>{option.available_quantity}</Link>
                  {!option.is_active && ' (turned off)'}
                </DetailRow>
              ))}
            </dl>
            {!product.has_options && (
              <div className="form-actions">
                <Link to={`/admin/inventory/${product.id}`} className="btn btn-secondary">
                  Manage stock
                </Link>
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">History</h2>
            </div>
            <dl className="detail-list">
              <DetailRow label="Created">{formatDateTime(product.created_at)}</DetailRow>
              <DetailRow label="Last updated">{formatDateTime(product.updated_at)}</DetailRow>
            </dl>
          </section>
        </div>
      </div>

      {changingCategory && product.category && (
        <MoveProductsDialog
          title="Change category"
          message={`${product.name} is in ${categoryPathLabel(product.category)}.`}
          categoryId={product.category.id}
          productIds={[product.id]}
          onMoved={(message) => {
            setChangingCategory(false)
            setFeedback({ tone: 'success', message })
            reload()
          }}
          onClose={() => setChangingCategory(false)}
        />
      )}

      {confirming && (
        <ConfirmDialog
          title={product.is_active ? 'Deactivate product' : 'Activate product'}
          message={
            product.is_active
              ? `${product.name} will be hidden from customers and can't be bought until it's activated again.`
              : `${product.name} will be visible to customers again, as long as its shop and category are active.`
          }
          confirmLabel={product.is_active ? 'Deactivate product' : 'Activate product'}
          confirmVariant={product.is_active ? 'danger' : 'success'}
          submitting={submitting}
          error={actionError}
          onConfirm={toggleActive}
          onCancel={() => {
            if (!submitting) {
              setConfirming(false)
            }
          }}
        />
      )}
    </div>
  )
}

export function ProductDetailPage() {
  const { productId } = useParams()
  const id = parseId(productId)
  if (!id) {
    return <NotFound title="Product not found" backTo="/admin/products" backLabel="Back to products" />
  }
  return <ProductDetail key={id} productId={id} />
}
