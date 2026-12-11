import type { SellerOrderAction } from '../../../services/sellerOrderService'
import type { OrderItem, OrderStatus } from '../../../types'

interface SellerActionConfig {
  action: SellerOrderAction
  from: OrderStatus
  buttonLabel: string
  describe: (count: number) => string
}

export const SELLER_ACTIONS: SellerActionConfig[] = [
  {
    action: 'confirm',
    from: 'PENDING',
    buttonLabel: 'Confirm items',
    describe: (count) => `Confirm ${count} pending ${count === 1 ? 'item' : 'items'} in this order.`,
  },
  {
    action: 'process',
    from: 'CONFIRMED',
    buttonLabel: 'Start processing',
    describe: (count) => `Move ${count} confirmed ${count === 1 ? 'item' : 'items'} to processing.`,
  },
  {
    action: 'ship',
    from: 'PROCESSING',
    buttonLabel: 'Mark shipped',
    describe: (count) => `Mark ${count} ${count === 1 ? 'item' : 'items'} as shipped. Customers can't cancel shipped items.`,
  },
  {
    action: 'deliver',
    from: 'SHIPPED',
    buttonLabel: 'Mark delivered',
    describe: (count) => `Mark ${count} shipped ${count === 1 ? 'item' : 'items'} as delivered.`,
  },
]

export function availableActions(items: OrderItem[]) {
  return SELLER_ACTIONS.map((config) => ({
    ...config,
    count: items.filter((item) => item.status === config.from).length,
  })).filter((config) => config.count > 0)
}
