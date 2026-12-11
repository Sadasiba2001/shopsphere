import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import type { AdminProduct } from '../../../types'
import { UNASSIGNED_LABEL } from '../../../utils/categoryTree'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'

/** Grid-view card for the admin product list. Reuses the catalog's product-card styles. */
export function AdminProductCard({ product }: { product: AdminProduct }) {
  const productPath = `/admin/products/${product.id}`
  return (
    <article className="product-card admin-product-card">
      <Link to={productPath} className="product-card-media" tabIndex={-1} aria-hidden="true">
        {product.main_thumbnail ? (
          <img src={product.main_thumbnail} alt="" loading="lazy" />
        ) : (
          <span className="product-card-placeholder">
            <Icon name="package" size={32} />
          </span>
        )}
      </Link>
      <div className="product-card-body">
        <p className="product-card-category">{product.category?.name ?? UNASSIGNED_LABEL}</p>
        <h3 className="product-card-title">
          <Link to={productPath}>{product.name}</Link>
        </h3>
        <p className="product-card-shop">
          by <Link to={`/admin/shops/${product.shop.id}`}>{product.shop.name}</Link> · SKU {product.sku}
        </p>
        <div className="product-card-footer">
          <span className="product-card-price">
            <ProductPrice product={product} />
          </span>
          <ProductStatusBadge product={product} />
        </div>
        <div className="admin-product-card-stock">
          <StockBadge quantity={product.available_quantity} />
          <span className="cell-secondary">{product.available_quantity} available</span>
        </div>
      </div>
    </article>
  )
}
