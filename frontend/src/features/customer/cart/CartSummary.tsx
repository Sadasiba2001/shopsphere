import type { ReactNode } from 'react'

import type { CartTotals } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'

interface CartSummaryProps {
  totals: CartTotals
  totalLabel?: string
  children?: ReactNode
}

export function CartSummary({ totals, totalLabel = 'Total', children }: CartSummaryProps) {
  const hasCoupon = Number(totals.coupon_discount ?? 0) > 0
  const hasDiscount = Number(totals.discount_total) > 0
  return (
    <section className="card order-summary" aria-label="Order summary">
      <h2 className="card-title">Order summary</h2>
      <dl className="summary-list">
        <div>
          <dt>Items</dt>
          <dd>{totals.item_count}</dd>
        </div>
        <div>
          <dt>Subtotal</dt>
          <dd>{formatCurrency(totals.subtotal)}</dd>
        </div>
        {hasDiscount && (
          <div className="summary-discount">
            <dt>Discounts</dt>
            <dd>−{formatCurrency(totals.discount_total)}</dd>
          </div>
        )}
        {hasCoupon && (
          <div className="summary-discount">
            <dt>Coupon {totals.coupon_code}</dt>
            <dd>−{formatCurrency(totals.coupon_discount)}</dd>
          </div>
        )}
        {totals.item_count > 0 && (
          <div>
            <dt>Delivery</dt>
            <dd>{Number(totals.delivery_charge) > 0 ? formatCurrency(totals.delivery_charge) : 'Free'}</dd>
          </div>
        )}
        <div className="summary-total">
          <dt>{totalLabel}</dt>
          <dd>{formatCurrency(totals.total)}</dd>
        </div>
      </dl>
      {children}
    </section>
  )
}
