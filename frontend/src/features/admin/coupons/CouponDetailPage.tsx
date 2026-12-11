import { useCallback, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Badge } from '../../../components/ui/Badge'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { getCoupon, setCouponActive, type CouponResult } from '../../../services/adminCouponService'
import { errorMessage } from '../../../services/api'
import { parseId } from '../../../utils/queryParams'
import { COUPON_STATE_LABELS, COUPON_STATE_TONES, describeDiscount, describeUsage } from './couponDisplay'
import { CouponForm } from './CouponForm'

function CouponDetail({ couponId }: { couponId: number }) {
  const location = useLocation()
  const loadCoupon = useCallback(() => getCoupon(couponId), [couponId])
  const { data: coupon, error, errorStatus, loading, reload, setData } = useAsync(loadCoupon)
  const [message, setMessage] = useState<string | null>(
    (location.state as { savedMessage?: string } | null)?.savedMessage ?? null,
  )
  const [confirming, setConfirming] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  if (loading) {
    return <PageLoader label="Loading coupon" />
  }
  if (errorStatus === 404) {
    return <NotFound title="Coupon not found" backTo="/admin/coupons" backLabel="Back to coupons" />
  }
  if (error || !coupon) {
    return (
      <LoadError title="We couldn't load this coupon." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const handleSaved = (result: CouponResult) => {
    setData(result.coupon)
    setMessage(result.message)
  }

  const toggleActive = async () => {
    setSubmitting(true)
    setActionError(null)
    try {
      handleSaved(await setCouponActive(coupon.id, !coupon.is_active))
      setConfirming(false)
    } catch (failure) {
      setActionError(errorMessage(failure))
    } finally {
      setSubmitting(false)
    }
  }

  const actionLabel = coupon.is_active ? 'Deactivate coupon' : 'Activate coupon'
  const actionVariant = coupon.is_active ? 'danger' : 'success'

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/coupons">Coupons</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{coupon.code}</span>
          </>
        }
        title={coupon.code}
        badge={<Badge tone={COUPON_STATE_TONES[coupon.state]}>{COUPON_STATE_LABELS[coupon.state]}</Badge>}
        description={`${describeDiscount(coupon)} off · Used ${describeUsage(coupon)}`}
        actions={
          <Button
            variant={actionVariant}
            onClick={() => {
              setActionError(null)
              setConfirming(true)
            }}
          >
            {actionLabel}
          </Button>
        }
      />
      {message && (
        <Alert tone="success" onDismiss={() => setMessage(null)}>
          {message}
        </Alert>
      )}
      <CouponForm key={coupon.updated_at} coupon={coupon} onSaved={handleSaved} />
      {confirming && (
        <ConfirmDialog
          title={actionLabel}
          message={
            coupon.is_active
              ? "Customers won't be able to use this coupon. Orders already placed keep their discount."
              : 'Customers can use this coupon again within its dates and limits.'
          }
          confirmLabel={actionLabel}
          confirmVariant={actionVariant}
          submitting={submitting}
          error={actionError}
          onConfirm={toggleActive}
          onCancel={() => !submitting && setConfirming(false)}
        />
      )}
    </div>
  )
}

export function CouponDetailPage() {
  const { couponId } = useParams()
  const id = parseId(couponId)
  if (!id) {
    return <NotFound title="Coupon not found" backTo="/admin/coupons" backLabel="Back to coupons" />
  }
  return <CouponDetail key={id} couponId={id} />
}
