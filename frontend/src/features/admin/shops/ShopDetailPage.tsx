import { useCallback, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { EmailLink } from '../../../components/common/EmailLink'
import { NotFound } from '../../../components/common/NotFound'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import {
  approveShop,
  getShop,
  reactivateShop,
  rejectShop,
  suspendShop,
  type ShopActionResult,
} from '../../../services/adminShopService'
import { ApiError, errorMessage, fieldErrorsOf } from '../../../services/api'
import type { AdminShop } from '../../../types'
import { formatDate, formatDateTime } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import {
  ADMIN_REASON_MAX_LENGTH,
  SHOP_ACTION_CONFIG,
  SHOP_ACTIONS_BY_STATUS,
  type ShopAction,
} from './shopActions'

const ACTION_HANDLERS: Record<ShopAction, (shopId: number, reason: string) => Promise<ShopActionResult>> = {
  approve: (shopId) => approveShop(shopId),
  reject: rejectShop,
  suspend: suspendShop,
  reactivate: (shopId) => reactivateShop(shopId),
}

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

function display(value: string | null | undefined): string {
  return value && value.trim() ? value : '—'
}

function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </>
  )
}

function StatusNotice({ shop }: { shop: AdminShop }) {
  switch (shop.approval_status) {
    case 'DRAFT':
      return (
        <Alert tone="info" title="Draft">
          The seller hasn't submitted this shop for approval yet, so there's nothing to review.
        </Alert>
      )
    case 'PENDING':
      return (
        <Alert tone="warning" title="Waiting for your review">
          Submitted on {formatDateTime(shop.submitted_at)}. Check the business details, then approve or reject the
          application.
        </Alert>
      )
    case 'APPROVED':
      return (
        <Alert tone="success" title="Approved">
          This shop can sell on {APP_NAME}.
        </Alert>
      )
    case 'REJECTED':
      return (
        <Alert tone="error" title={`Rejected on ${formatDateTime(shop.reviewed_at)}`}>
          <p className="text-pre-wrap">{shop.rejection_reason}</p>
          <p className="alert-note">
            The seller can update the details and resubmit, or resubmit without changes.
          </p>
        </Alert>
      )
    case 'SUSPENDED':
      return (
        <Alert tone="error" title={`Suspended on ${formatDateTime(shop.suspended_at)}`}>
          <p className="text-pre-wrap">{shop.suspension_reason}</p>
        </Alert>
      )
    case 'CLOSED':
      return (
        <Alert tone="info" title="Closed">
          The seller's account was deleted, so this shop can't be reopened. Its details, products and orders are kept for
          your records.
        </Alert>
      )
  }
}

function ShopDetail({ shopId }: { shopId: number }) {
  const loadShop = useCallback(() => getShop(shopId), [shopId])
  const { data: shop, error, errorStatus, loading, reload, setData } = useAsync(loadShop)
  const [pendingAction, setPendingAction] = useState<ShopAction | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [reasonError, setReasonError] = useState<string | undefined>()
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  if (loading) {
    return <PageLoader label="Loading shop" />
  }

  if (errorStatus === 404) {
    return <NotFound title="Shop not found" message={error ?? undefined} backTo="/admin/shops" backLabel="Back to all shops" />
  }

  if (error || !shop) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this shop."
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

  const openAction = (action: ShopAction) => {
    setActionError(null)
    setReasonError(undefined)
    setPendingAction(action)
  }

  const closeAction = () => {
    if (!submitting) {
      setPendingAction(null)
    }
  }

  const confirmAction = async (reason: string) => {
    if (!pendingAction) {
      return
    }
    setSubmitting(true)
    setActionError(null)
    setReasonError(undefined)
    try {
      const result = await ACTION_HANDLERS[pendingAction](shop.id, reason)
      setData(result.shop)
      setFeedback({ tone: 'success', message: result.message })
      setPendingAction(null)
    } catch (actionFailure) {
      if (actionFailure instanceof ApiError && actionFailure.status === 409) {
        setPendingAction(null)
        setFeedback({ tone: 'error', message: `${actionFailure.message} The shop has been refreshed.` })
        reload()
      } else {
        setActionError(errorMessage(actionFailure))
        setReasonError(fieldErrorsOf(actionFailure).reason?.[0])
      }
    } finally {
      setSubmitting(false)
    }
  }

  const actions = SHOP_ACTIONS_BY_STATUS[shop.approval_status]
  const actionConfig = pendingAction ? SHOP_ACTION_CONFIG[pendingAction] : null
  const address = [shop.address, shop.city, shop.state, shop.postal_code, shop.country].filter(Boolean).join(', ')

  return (
    <div className="stack">
      <div className="page-intro">
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          <Link to="/admin/shops">All shops</Link>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{shop.name}</span>
        </nav>
        <div className="page-header">
          <div>
            <div className="page-header-title">
              <h1 className="page-title">{shop.name}</h1>
              <ShopStatusBadge status={shop.approval_status} />
            </div>
            <p className="page-description">Slug: {shop.slug}</p>
          </div>
          {actions.length > 0 && (
            <div className="page-actions">
              {actions.map((action) => (
                <Button key={action} variant={SHOP_ACTION_CONFIG[action].buttonVariant} onClick={() => openAction(action)}>
                  {SHOP_ACTION_CONFIG[action].buttonLabel}
                </Button>
              ))}
            </div>
          )}
        </div>
      </div>

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <StatusNotice shop={shop} />

      <div className="grid content-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Business details</h2>
          </div>
          <dl className="detail-list">
            <DetailRow label="Business email">{display(shop.business_email)}</DetailRow>
            <DetailRow label="Business phone">{display(shop.business_phone)}</DetailRow>
            <DetailRow label="GST number">{display(shop.gst_number)}</DetailRow>
            <DetailRow label="Address">{display(address)}</DetailRow>
            <DetailRow label="Description">
              <span className="text-pre-wrap">{display(shop.description)}</span>
            </DetailRow>
          </dl>
        </section>

        <div className="stack">
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Seller</h2>
            </div>
            <dl className="detail-list">
              <DetailRow label="Name">{formatName(shop.owner)}</DetailRow>
              <DetailRow label="Email">
                <EmailLink email={shop.owner.email} />
              </DetailRow>
              <DetailRow label="User ID">{shop.owner.id}</DetailRow>
            </dl>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Catalog</h2>
            </div>
            <div className="table-actions">
              <Link to={`/admin/products?shop=${shop.id}`} className="btn btn-secondary">
                Products
              </Link>
              <Link to={`/admin/inventory?shop=${shop.id}`} className="btn btn-secondary">
                Inventory
              </Link>
              <Link to={`/admin/inventory/movements?shop=${shop.id}`} className="btn btn-secondary">
                Stock movements
              </Link>
              <Link to={`/admin/orders?shop=${shop.id}`} className="btn btn-secondary">
                Orders
              </Link>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Review history</h2>
            </div>
            <dl className="detail-list">
              <DetailRow label="Can sell">{shop.can_sell ? 'Yes' : 'No'}</DetailRow>
              <DetailRow label="Created">{formatDate(shop.created_at)}</DetailRow>
              <DetailRow label="Submitted">{formatDateTime(shop.submitted_at)}</DetailRow>
              <DetailRow label="Last reviewed">{formatDateTime(shop.reviewed_at)}</DetailRow>
              <DetailRow label="Reviewed by">{shop.reviewed_by ? formatName(shop.reviewed_by) : '—'}</DetailRow>
              <DetailRow label="Last updated">{formatDateTime(shop.updated_at)}</DetailRow>
            </dl>
          </section>
        </div>
      </div>

      {pendingAction && actionConfig && (
        <ConfirmDialog
          title={actionConfig.dialogTitle}
          message={actionConfig.describe(shop.name)}
          confirmLabel={actionConfig.confirmLabel}
          confirmVariant={actionConfig.buttonVariant}
          reasonField={
            actionConfig.requiresReason
              ? {
                  label: actionConfig.reasonLabel ?? 'Reason',
                  placeholder: actionConfig.reasonPlaceholder,
                  maxLength: ADMIN_REASON_MAX_LENGTH,
                }
              : undefined
          }
          submitting={submitting}
          error={actionError}
          reasonError={reasonError}
          onConfirm={confirmAction}
          onCancel={closeAction}
        />
      )}
    </div>
  )
}

export function ShopDetailPage() {
  const { shopId } = useParams()
  const id = Number(shopId)
  if (!Number.isInteger(id) || id <= 0) {
    return <NotFound title="Shop not found" backTo="/admin/shops" backLabel="Back to all shops" />
  }
  return <ShopDetail key={id} shopId={id} />
}
