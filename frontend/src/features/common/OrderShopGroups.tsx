import type { OrderShopGroup } from '../../types'
import { OrderItemLines, type OrderItemLinesProps } from './OrderItemLines'

interface OrderShopGroupsProps extends Pick<OrderItemLinesProps, 'history' | 'renderAction'> {
  shops: OrderShopGroup[]
}

export function OrderShopGroups({ shops, ...lineProps }: OrderShopGroupsProps) {
  return (
    <>
      {shops.map((shop) => (
        <section key={shop.id} className="card" aria-label={`Items from ${shop.name}`}>
          <div className="card-header">
            <h2 className="card-title">{shop.name}</h2>
            <span className="cell-secondary">
              {shop.items.length} {shop.items.length === 1 ? 'item' : 'items'}
            </span>
          </div>
          <OrderItemLines items={shop.items} {...lineProps} />
        </section>
      ))}
    </>
  )
}
