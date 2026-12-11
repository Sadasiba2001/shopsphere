import type { ReactNode } from 'react'

import type { Order } from '../../types'
import { CartSummary } from '../customer/cart/CartSummary'

export function OrderTotals({ order, children }: { order: Order; children?: ReactNode }) {
  return (
    <CartSummary
      totals={{
        item_count: order.item_count,
        subtotal: order.subtotal,
        discount_total: order.discount_amount,
        coupon_code: order.coupon_code,
        coupon_discount: order.coupon_discount,
        delivery_charge: order.delivery_charge,
        total: order.total_amount,
      }}
    >
      {children}
    </CartSummary>
  )
}
