import { useCallback, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import { DetailRow } from '../../components/common/DetailRow'
import { LoadError } from '../../components/common/LoadError'
import { NotFound } from '../../components/common/NotFound'
import { PageHeader } from '../../components/common/PageHeader'
import { PageLoader } from '../../components/common/PageLoader'
import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { useAsync } from '../../hooks/useAsync'
import { ApiError, errorMessage } from '../../services/api'
import { getReturn, runReturnAction, type ReturnActionInput, type ReturnScope } from '../../services/returnService'
import type { ReturnAction, ReturnRequest } from '../../types'
import { formatCurrency } from '../../utils/formatCurrency'
import { formatDateTime } from '../../utils/formatDate'
import { parseId } from '../../utils/queryParams'
import { OrderItemLines } from '../common/OrderItemLines'
import { RefundStatusBadge } from '../common/PaymentBadges'
import { ReturnActionDialog } from './ReturnActionDialog'
import { ReturnHistoryList } from './ReturnHistoryList'
import { RETURN_ACTIONS, RETURN_SCOPES } from './returnScopes'
import { RETURN_REASON_LABELS } from './returnStatus'
import { ReturnStatusBadge } from './ReturnStatusBadge'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

function ReturnRefund({ request }: { request: ReturnRequest }) {
  if (!request.refund) {
    return (
      <>
        {formatCurrency(request.refund_amount)}
        {request.status !== 'COMPLETED' && ' after the item is received'}
      </>
    )
  }
  return (
    <>
      {formatCurrency(request.refund.amount)} <RefundStatusBadge status={request.refund.status} />
      {request.refund.payment_id && (
        <>
          {' '}
          <Link to={`/admin/payments/${request.refund.payment_id}`}>View payment</Link>
        </>
      )}
    </>
  )
}

function ReturnDetail({ scope, returnId }: { scope: ReturnScope; returnId: number }) {
  const location = useLocation()
  const savedMessage = (location.state as { savedMessage?: string } | null)?.savedMessage
  const { listPath, orderPath, title } = RETURN_SCOPES[scope]
  const loadReturn = useCallback(() => getReturn(scope, returnId), [scope, returnId])
  const { data: request, error, errorStatus, loading, reload, setData } = useAsync(loadReturn)
  const [pendingAction, setPendingAction] = useState<ReturnAction | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(
    savedMessage ? { tone: 'success', message: savedMessage } : null,
  )

  if (loading) {
    return <PageLoader label="Loading return" />
  }
  if (errorStatus === 404) {
    return <NotFound title="Return not found" backTo={listPath} backLabel="Back to returns" />
  }
  if (error || !request) {
    return (
      <LoadError title="We couldn't load this return." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const pendingConfig = pendingAction && RETURN_ACTIONS[scope][pendingAction]

  const submit = async (action: ReturnAction, input?: ReturnActionInput) => {
    setSubmitting(true)
    setActionError(null)
    try {
      const result = await runReturnAction(scope, request.id, action, input)
      setData(result.returnRequest)
      setFeedback({
        tone: result.returnRequest.refund?.status === 'FAILED' ? 'error' : 'success',
        message: result.message,
      })
      setPendingAction(null)
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        setPendingAction(null)
        setFeedback({ tone: 'error', message: `${failure.message} The return has been refreshed.` })
        reload()
      } else {
        setActionError(errorMessage(failure))
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to={listPath}>{title}</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{request.reference}</span>
          </>
        }
        title={request.reference}
        badge={<ReturnStatusBadge status={request.status} />}
        description={`Requested on ${formatDateTime(request.created_at)}`}
        actions={
          request.actions.length > 0 ? (
            <div className="page-actions">
              {request.actions.map((action) => {
                const config = RETURN_ACTIONS[scope][action]
                return (
                  config && (
                    <Button
                      key={action}
                      variant={config.variant}
                      onClick={() => {
                        setActionError(null)
                        setPendingAction(action)
                      }}
                    >
                      {config.label}
                    </Button>
                  )
                )
              })}
            </div>
          ) : undefined
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <div className="grid content-grid">
        <section className="card" aria-label="Return details">
          <div className="card-header">
            <h2 className="card-title">Details</h2>
          </div>
          <dl className="detail-list">
            <DetailRow label="Order">
              <Link to={`${orderPath}/${request.order.id}`}>{request.order.order_number}</Link>
            </DetailRow>
            {request.customer && (
              <DetailRow label="Customer">
                <Link to={`/admin/users/${request.customer.id}`}>{request.customer.email}</Link>
              </DetailRow>
            )}
            <DetailRow label="Reason">{RETURN_REASON_LABELS[request.reason]}</DetailRow>
            {request.details && (
              <DetailRow label="Details">
                <span className="text-pre-wrap">{request.details}</span>
              </DetailRow>
            )}
            <DetailRow label="Refund">
              <ReturnRefund request={request} />
            </DetailRow>
            {request.status === 'COMPLETED' && request.is_restocked !== undefined && (
              <DetailRow label="Added back to stock">{request.is_restocked ? 'Yes' : 'No'}</DetailRow>
            )}
          </dl>
        </section>

        <section className="card" aria-label="Returned item">
          <div className="card-header">
            <h2 className="card-title">Item</h2>
          </div>
          <OrderItemLines items={[request.item]} showShop />
        </section>
      </div>

      <section className="card" aria-label="Return history">
        <div className="card-header">
          <h2 className="card-title">History</h2>
        </div>
        <ReturnHistoryList history={request.history} />
      </section>

      {pendingAction && pendingConfig && (
        <ReturnActionDialog
          action={pendingAction}
          config={pendingConfig}
          submitting={submitting}
          error={actionError}
          onConfirm={(input) => submit(pendingAction, input)}
          onClose={() => setPendingAction(null)}
        />
      )}
    </div>
  )
}

export function ReturnDetailPage({ scope }: { scope: ReturnScope }) {
  const { returnId } = useParams()
  const id = parseId(returnId)
  if (!id) {
    return <NotFound title="Return not found" backTo={RETURN_SCOPES[scope].listPath} backLabel="Back to returns" />
  }
  return <ReturnDetail key={id} scope={scope} returnId={id} />
}
