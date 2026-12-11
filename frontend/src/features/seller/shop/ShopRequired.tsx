import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import type { Shop } from '../../../types'
import { useSellerShop } from './sellerShopState'

interface ShopRequiredProps {
  children: (shop: Shop) => ReactNode
}

export function ShopRequired({ children }: ShopRequiredProps) {
  const { shop, status, error, reload } = useSellerShop()

  if (status === 'loading') {
    return <PageLoader label="Loading your shop" />
  }

  if (status === 'error' || (status === 'ready' && !shop)) {
    return (
      <Alert
        tone="error"
        title="We couldn't load your shop."
        action={
          <Button variant="secondary" onClick={reload}>
            Try again
          </Button>
        }
      >
        {error}
      </Alert>
    )
  }

  if (status === 'missing' || !shop) {
    return (
      <div className="card empty-state">
        <span className="icon-tile">
          <Icon name="store" />
        </span>
        <h2 className="card-title">Set up your shop first</h2>
        <p>Create your shop and get it approved before you add products and manage stock.</p>
        <Link to="/seller/shop" className="btn btn-primary">
          Create your shop
        </Link>
      </div>
    )
  }

  return children(shop)
}
