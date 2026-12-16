import type { CatalogProductCard } from '../../../types'
import { ProductCard } from './ProductCard'

interface ProductGridProps {
  products: CatalogProductCard[]
  label: string
  priorityCount?: number
}

export function ProductGrid({ products, label, priorityCount = 0 }: ProductGridProps) {
  return (
    <ul className="product-grid" aria-label={label}>
      {products.map((product, index) => (
        <li key={product.id}>
          <ProductCard product={product} priority={index < priorityCount} />
        </li>
      ))}
    </ul>
  )
}
