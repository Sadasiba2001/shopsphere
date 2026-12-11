import type { AdminProduct } from '../../types'
import { formatCurrency } from '../../utils/formatCurrency'

export function ProductPrice({ product }: { product: Pick<AdminProduct, 'price' | 'discount_price' | 'effective_price'> }) {
  return (
    <span className="text-nowrap">
      {formatCurrency(product.effective_price)}
      {product.discount_price && <span className="price-original">{formatCurrency(product.price)}</span>}
    </span>
  )
}
