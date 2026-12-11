import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { LoadError } from '../../components/common/LoadError'
import { PageLoader } from '../../components/common/PageLoader'
import { Button } from '../../components/ui/Button'
import { useAsync } from '../../hooks/useAsync'
import { listOrderReturnStates } from '../../services/returnService'
import type { ItemReturnState, OrderItem } from '../../types'
import { orderItemName } from '../../utils/productOptions'
import { ReturnRequestDialog } from './ReturnRequestDialog'
import { ReturnStatusBadge } from './ReturnStatusBadge'

interface ItemReturnProps {
  item: OrderItem
  state: ItemReturnState
  onReturn: () => void
}

function ItemReturn({ item, state, onReturn }: ItemReturnProps) {
  return (
    <li className="checkout-line">
      <div className="checkout-line-info">
        <span className="cell-primary">{orderItemName(item)}</span>
        {state.return_request && (
          <span>
            <ReturnStatusBadge status={state.return_request.status} />
          </span>
        )}
        {!state.return_request && state.blocked_reason && (
          <span className="cell-secondary">{state.blocked_reason}</span>
        )}
      </div>
      {state.return_request && <Link to={`/my-returns/${state.return_request.id}`}>View return</Link>}
      {state.can_return && (
        <Button variant="secondary" aria-label={`Return ${orderItemName(item)}`} onClick={onReturn}>
          Return item
        </Button>
      )}
    </li>
  )
}

export function OrderReturns({ orderId, items }: { orderId: number; items: OrderItem[] }) {
  const navigate = useNavigate()
  const loadStates = useCallback(() => listOrderReturnStates(orderId), [orderId])
  const { data: states, error, loading, reload } = useAsync(loadStates)
  const [returning, setReturning] = useState<OrderItem | null>(null)

  return (
    <section className="card" aria-label="Returns">
      <div className="card-header">
        <h2 className="card-title">Returns</h2>
      </div>
      {loading && <PageLoader label="Loading return options" />}
      {error && (
        <LoadError title="We couldn't load the return options." onRetry={reload}>
          {error}
        </LoadError>
      )}
      {states && (
        <ul className="checkout-lines">
          {items.map((item) => {
            const state = states.find((candidate) => candidate.order_item_id === item.id)
            return state && <ItemReturn key={item.id} item={item} state={state} onReturn={() => setReturning(item)} />
          })}
        </ul>
      )}
      {returning && (
        <ReturnRequestDialog
          item={returning}
          onRequested={({ returnRequest, message }) =>
            navigate(`/my-returns/${returnRequest.id}`, { state: { savedMessage: message } })
          }
          onClose={() => setReturning(null)}
        />
      )}
    </section>
  )
}
