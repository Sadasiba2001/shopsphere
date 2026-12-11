import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { DetailRow } from '../../../components/common/DetailRow'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { getAdminPayment, retryRefund, syncAdminPayment, syncRefund } from '../../../services/adminPaymentService'
import { errorMessage } from '../../../services/api'
import type { AdminPaymentTransaction, AdminRefund, PaymentStatus } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { PaymentStatusBadge, RefundStatusBadge } from '../../common/PaymentBadges'
import { RefundDialog } from './RefundDialog'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

const UNSETTLED_STATUSES: PaymentStatus[] = ['PENDING', 'PROCESSING', 'FAILED']

const REFUND_TRIGGER_LABELS: Record<AdminRefund['trigger'], string> = {
  ADMIN: 'Requested by an admin',
  CANCELLATION: 'Order cancellation',
  RETURN: 'Return request',
}

const transactionColumns: TableColumn<AdminPaymentTransaction>[] = [
  {
    key: 'event',
    header: 'Event',
    render: (entry) => {
      const label = entry.transaction_type.replace(/_/g, ' ').toLowerCase()
      return <span className="cell-primary">{label.charAt(0).toUpperCase() + label.slice(1)}</span>
    },
  },
  { key: 'amount', header: 'Amount', render: (entry) => formatCurrency(entry.amount) },
  { key: 'source', header: 'Source', hideOn: 'mobile', render: (entry) => entry.source.toLowerCase() },
  { key: 'reference', header: 'Reference', hideOn: 'tablet', render: (entry) => entry.gateway_reference || '—' },
  { key: 'date', header: 'Date', render: (entry) => formatDateTime(entry.created_at) },
]

interface RefundListProps {
  refunds: AdminRefund[]
  busy: boolean
  onRetry: (refund: AdminRefund) => void
  onSync: (refund: AdminRefund) => void
}

function RefundList({ refunds, busy, onRetry, onSync }: RefundListProps) {
  if (refunds.length === 0) {
    return <p className="cell-secondary">No refunds for this payment.</p>
  }
  return (
    <ol className="order-timeline">
      {refunds.map((refund) => (
        <li key={refund.id} className="order-timeline-entry">
          <span className="cell-primary">
            {formatCurrency(refund.amount)} <RefundStatusBadge status={refund.status} />
          </span>
          <span className="cell-secondary">
            {formatDateTime(refund.created_at)} · {refund.reference}
          </span>
          <span className="cell-secondary">
            {REFUND_TRIGGER_LABELS[refund.trigger]}
            {refund.requested_by && ` · ${refund.requested_by.email}`}
          </span>
          <span className="text-pre-wrap">Reason: {refund.reason}</span>
          {refund.failure_reason && <span className="field-error">{refund.failure_reason}</span>}
          {refund.status === 'FAILED' && (
            <span>
              <Button variant="secondary" disabled={busy} onClick={() => onRetry(refund)}>
                Retry refund
              </Button>
            </span>
          )}
          {refund.status === 'PENDING' && (
            <span>
              <Button variant="secondary" disabled={busy} onClick={() => onSync(refund)}>
                Check refund status
              </Button>
            </span>
          )}
        </li>
      ))}
    </ol>
  )
}

function PaymentDetail({ paymentId }: { paymentId: number }) {
  const loadPayment = useCallback(() => getAdminPayment(paymentId), [paymentId])
  const { data: payment, error, errorStatus, loading, reload } = useAsync(loadPayment)
  const [refunding, setRefunding] = useState(false)
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  if (loading) {
    return <PageLoader label="Loading payment" />
  }
  if (errorStatus === 404) {
    return (
      <NotFound title="Payment not found" message={error ?? undefined} backTo="/admin/payments" backLabel="Back to payments" />
    )
  }
  if (error || !payment) {
    return (
      <LoadError title="We couldn't load this payment." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const run = async (action: () => Promise<string>) => {
    setBusy(true)
    try {
      setFeedback({ tone: 'success', message: await action() })
    } catch (actionFailure) {
      setFeedback({ tone: 'error', message: errorMessage(actionFailure) })
    } finally {
      setBusy(false)
      reload()
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/payments">Payments</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{payment.reference}</span>
          </>
        }
        title={payment.reference}
        badge={<PaymentStatusBadge status={payment.status} />}
        description={`Started on ${formatDateTime(payment.created_at)}`}
        actions={
          <>
            {UNSETTLED_STATUSES.includes(payment.status) && (
              <Button
                variant="secondary"
                loading={busy}
                onClick={() => run(() => syncAdminPayment(payment.id).then(() => 'Payment status updated.'))}
              >
                Check payment status
              </Button>
            )}
            {Number(payment.refundable_amount) > 0 && (
              <Button variant="danger" onClick={() => setRefunding(true)}>
                Refund
              </Button>
            )}
          </>
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <div className="grid content-grid">
        <section className="card" aria-label="Payment details">
          <div className="card-header">
            <h2 className="card-title">Details</h2>
          </div>
          <dl className="detail-list">
            <DetailRow label="Amount">{formatCurrency(payment.amount)}</DetailRow>
            <DetailRow label="Can be refunded">{formatCurrency(payment.refundable_amount)}</DetailRow>
            <DetailRow label="Order">
              <Link to={`/admin/orders/${payment.order_id}`}>{payment.order_number}</Link>
            </DetailRow>
            <DetailRow label="Customer">
              <Link to={`/admin/users/${payment.customer.id}`}>{payment.customer.email}</Link>
            </DetailRow>
            <DetailRow label="Method">{payment.method ? payment.method.toUpperCase() : '—'}</DetailRow>
            <DetailRow label="Paid on">{payment.paid_at ? formatDateTime(payment.paid_at) : '—'}</DetailRow>
            <DetailRow label="Razorpay order">{payment.razorpay_order_id}</DetailRow>
            <DetailRow label="Razorpay payment">{payment.razorpay_payment_id ?? '—'}</DetailRow>
            {payment.failure_reason && <DetailRow label="Problem">{payment.failure_reason}</DetailRow>}
          </dl>
        </section>

        <section className="card" aria-label="Refunds">
          <div className="card-header">
            <h2 className="card-title">Refunds</h2>
          </div>
          <RefundList
            refunds={payment.refunds}
            busy={busy}
            onRetry={(refund) => run(() => retryRefund(refund.id).then((result) => result.message))}
            onSync={(refund) => run(() => syncRefund(refund.id).then((result) => result.message))}
          />
        </section>
      </div>

      <section aria-label="Transaction history">
        <h2 className="section-title">Transaction history</h2>
        <Table
          caption="Transaction history"
          columns={transactionColumns}
          rows={payment.transactions}
          rowKey={(entry) => entry.id}
          emptyMessage="No transactions recorded yet."
        />
      </section>

      {refunding && (
        <RefundDialog
          payment={payment}
          onRefunded={(message) => {
            setRefunding(false)
            setFeedback({ tone: 'success', message })
            reload()
          }}
          onClose={() => setRefunding(false)}
        />
      )}
    </div>
  )
}

export function PaymentDetailPage() {
  const { paymentId } = useParams()
  const id = parseId(paymentId)
  if (!id) {
    return <NotFound title="Payment not found" backTo="/admin/payments" backLabel="Back to payments" />
  }
  return <PaymentDetail key={id} paymentId={id} />
}
