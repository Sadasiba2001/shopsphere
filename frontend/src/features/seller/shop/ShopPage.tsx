import { useState, type ReactNode } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { resubmitMyShop, submitMyShop, type ShopResult } from '../../../services/sellerShopService'
import type { Shop } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import { ShopForm } from './ShopForm'
import { useSellerShop } from './sellerShopState'
import {
  EDITABLE_STATUSES,
  missingForSubmission,
  REQUIRED_FOR_SUBMISSION,
  SHOP_FIELD_LABELS,
  type ShopField,
} from './shopFields'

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

function StatusNotice({ shop }: { shop: Shop }) {
  switch (shop.approval_status) {
    case 'DRAFT':
      return (
        <Alert tone="info" title="Finish setting up your shop">
          Fill in every required detail, then submit your shop for approval. You can start selling once an admin
          approves it.
        </Alert>
      )
    case 'PENDING':
      return (
        <Alert tone="warning" title="Waiting for approval">
          Submitted on {formatDateTime(shop.submitted_at)}. An admin is reviewing your shop. You can't edit the details
          while it's under review.
        </Alert>
      )
    case 'APPROVED':
      return (
        <Alert tone="success" title="Your shop is live">
          You can add products and manage stock. The shop name and GST number can no longer be changed.
        </Alert>
      )
    case 'REJECTED':
      return (
        <Alert tone="error" title={`Application rejected on ${formatDateTime(shop.reviewed_at)}`}>
          <p className="text-pre-wrap">{shop.rejection_reason}</p>
          <p className="alert-note">Fix the details above if needed, then resubmit your shop for approval.</p>
        </Alert>
      )
    case 'SUSPENDED':
      return (
        <Alert tone="error" title={`Suspended on ${formatDateTime(shop.suspended_at)}`}>
          <p className="text-pre-wrap">{shop.suspension_reason}</p>
          <p className="alert-note">
            Your products are hidden from customers. Contact ShopSphere support to get your shop reactivated.
          </p>
        </Alert>
      )
    case 'CLOSED':
      return (
        <Alert tone="info" title="Shop closed">
          This shop can no longer sell and can't be reopened.
        </Alert>
      )
  }
}

function SubmissionChecklist({ shop, serverMissing }: { shop: Shop; serverMissing: ShopField[] }) {
  const missing = new Set([...missingForSubmission(shop), ...serverMissing])
  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Ready to submit?</h2>
        <span className="text-muted">
          {REQUIRED_FOR_SUBMISSION.length - missing.size}/{REQUIRED_FOR_SUBMISSION.length}
        </span>
      </div>
      <ul className="checklist">
        {REQUIRED_FOR_SUBMISSION.map((field) => {
          const done = !missing.has(field)
          return (
            <li key={field} className={done ? 'is-done' : 'is-missing'}>
              <Icon name={done ? 'check' : 'close'} size={16} />
              <span>
                {SHOP_FIELD_LABELS[field]}
                <span className="sr-only">{done ? ' – done' : ' – missing'}</span>
              </span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function ShopDetails({ shop }: { shop: Shop }) {
  const address = [shop.address, shop.city, shop.state, shop.postal_code, shop.country].filter(Boolean).join(', ')
  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Shop details</h2>
      </div>
      <dl className="detail-list">
        <DetailRow label="Shop name">{shop.name}</DetailRow>
        <DetailRow label="Description">
          <span className="text-pre-wrap">{display(shop.description)}</span>
        </DetailRow>
        <DetailRow label="Business email">{display(shop.business_email)}</DetailRow>
        <DetailRow label="Business phone">{display(shop.business_phone)}</DetailRow>
        <DetailRow label="GST number">{display(shop.gst_number)}</DetailRow>
        <DetailRow label="Address">{display(address)}</DetailRow>
        <DetailRow label="Created">{formatDateTime(shop.created_at)}</DetailRow>
        <DetailRow label="Last updated">{formatDateTime(shop.updated_at)}</DetailRow>
      </dl>
    </section>
  )
}

function ExistingShop({ shop }: { shop: Shop }) {
  const { setShop } = useSellerShop()
  const [editing, setEditing] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [serverMissing, setServerMissing] = useState<ShopField[]>([])
  const [feedback, setFeedback] = useState<string | null>(null)

  const canEdit = EDITABLE_STATUSES.includes(shop.approval_status)
  const submitAction = shop.approval_status === 'DRAFT' ? 'submit' : shop.approval_status === 'REJECTED' ? 'resubmit' : null
  const missing = missingForSubmission(shop)

  const handleSaved = (result: ShopResult) => {
    setShop(result.shop)
    setEditing(false)
    setServerMissing([])
    setFeedback(result.message)
  }

  const handleSubmit = async () => {
    setSubmitting(true)
    setSubmitError(null)
    try {
      const result = submitAction === 'resubmit' ? await resubmitMyShop() : await submitMyShop()
      setShop(result.shop)
      setFeedback(result.message)
      setConfirming(false)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      const missingFields = REQUIRED_FOR_SUBMISSION.filter((field) => fieldErrors[field])
      if (missingFields.length > 0) {
        setServerMissing(missingFields)
        setConfirming(false)
        setFeedback(null)
      }
      setSubmitError(errorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        title={shop.name}
        badge={<ShopStatusBadge status={shop.approval_status} />}
        description={`Shop URL name: ${shop.slug}`}
        actions={
          !editing && (
            <>
              {canEdit && (
                <Button variant="secondary" onClick={() => setEditing(true)}>
                  Edit details
                </Button>
              )}
              {submitAction && (
                <Button
                  onClick={() => {
                    setSubmitError(null)
                    setConfirming(true)
                  }}
                  disabled={missing.length > 0}
                >
                  {submitAction === 'resubmit' ? 'Resubmit for approval' : 'Submit for approval'}
                </Button>
              )}
            </>
          )
        }
      />

      {feedback && (
        <Alert tone="success" onDismiss={() => setFeedback(null)}>
          {feedback}
        </Alert>
      )}
      {submitError && !confirming && (
        <Alert tone="error" title="Your shop couldn't be submitted" onDismiss={() => setSubmitError(null)}>
          {submitError}
        </Alert>
      )}

      <StatusNotice shop={shop} />

      {editing ? (
        <section className="card form-card">
          <div className="card-header">
            <h2 className="card-title">Edit shop details</h2>
          </div>
          <ShopForm shop={shop} onSaved={handleSaved} onCancel={() => setEditing(false)} />
        </section>
      ) : (
        <div className="grid content-grid">
          <ShopDetails shop={shop} />
          {submitAction && <SubmissionChecklist shop={shop} serverMissing={serverMissing} />}
        </div>
      )}

      {confirming && submitAction && (
        <ConfirmDialog
          title={submitAction === 'resubmit' ? 'Resubmit your shop' : 'Submit your shop'}
          message="An admin will review your shop details. You can't edit them while the review is in progress."
          confirmLabel={submitAction === 'resubmit' ? 'Resubmit for approval' : 'Submit for approval'}
          submitting={submitting}
          error={submitError}
          onConfirm={handleSubmit}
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

export function ShopPage() {
  const { shop, status, error, reload, setShop } = useSellerShop()
  const [created, setCreated] = useState<string | null>(null)

  if (status === 'loading') {
    return <PageLoader label="Loading your shop" />
  }

  if (status === 'error') {
    return (
      <Alert
        tone="error"
        title="We couldn't load your shop."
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

  if (status === 'missing' || !shop) {
    return (
      <div className="stack">
        <PageHeader title="Create your shop" />
        <section className="card form-card">
          <ShopForm
            shop={null}
            onSaved={(result) => {
              setCreated(result.message)
              setShop(result.shop)
            }}
          />
        </section>
      </div>
    )
  }

  return (
    <>
      {created && (
        <div className="filter-chips">
          <Alert tone="success" onDismiss={() => setCreated(null)}>
            {created} Fill in the remaining details and submit it for approval.
          </Alert>
        </div>
      )}
      <ExistingShop key={shop.id} shop={shop} />
    </>
  )
}
