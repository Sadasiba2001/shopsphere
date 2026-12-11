import type { ReactNode } from 'react'

import type { OrderHistoryEntry, OrderItem } from '../../types'
import { formatCurrency } from '../../utils/formatCurrency'
import { orderItemName } from '../../utils/productOptions'
import { OrderStatusBadge } from './OrderStatusBadge'
import { cancellationNote } from './orderStatus'
import { ProductThumb } from './ProductThumb'

export interface OrderItemLinesProps {
  items: OrderItem[]
  history?: OrderHistoryEntry[]
  showShop?: boolean
  renderAction?: (item: OrderItem) => ReactNode
}

export function OrderItemLines({ items, history = [], showShop = false, renderAction }: OrderItemLinesProps) {
  return (
    <ul className="checkout-lines">
      {items.map((item) => (
        <li key={item.id} className="checkout-line">
          <ProductThumb src={item.product_image} alt="" />
          <div className="checkout-line-info">
            <span className="cell-primary">{orderItemName(item)}</span>
            <span className="cell-secondary">
              {item.quantity} × {formatCurrency(item.unit_price)} · SKU {item.product_sku}
            </span>
            {Number(item.discount_amount) > 0 && (
              <span className="cell-secondary">Discount −{formatCurrency(item.discount_amount)}</span>
            )}
            {Number(item.coupon_discount) > 0 && (
              <span className="cell-secondary">Coupon −{formatCurrency(item.coupon_discount)}</span>
            )}
            {showShop && <span className="cell-secondary">Sold by {item.shop.name}</span>}
            <span>
              <OrderStatusBadge status={item.status} />
            </span>
            {item.status === 'CANCELLED' && (
              <span className="cell-secondary text-pre-wrap">{cancellationNote(history, item.id)}</span>
            )}
            {renderAction?.(item)}
          </div>
          <span className="checkout-line-total">{formatCurrency(item.item_total)}</span>
        </li>
      ))}
    </ul>
  )
}
