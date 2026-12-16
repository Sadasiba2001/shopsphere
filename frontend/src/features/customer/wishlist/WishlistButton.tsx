import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { useAuth } from '../../../hooks/useAuth'
import { errorMessage } from '../../../services/api'
import type { CatalogProduct } from '../../../types'
import { useWishlist } from './wishlistState'

interface WishlistButtonProps {
  product: Pick<CatalogProduct, 'id' | 'name'>
  showLabel?: boolean
}

export function WishlistButton({ product, showLabel = false }: WishlistButtonProps) {
  const { user, status } = useAuth()
  const { productIds, add, remove } = useWishlist()
  const location = useLocation()
  const navigate = useNavigate()
  const [saving, setSaving] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const saved = productIds.has(product.id)

  if (status === 'loading' || (user && user.role !== 'CUSTOMER')) {
    return null
  }

  const toggle = async () => {
    if (!user) {
      navigate('/login', { state: { from: { pathname: location.pathname, search: location.search } } })
      return
    }
    setSaving(true)
    setFailure(null)
    try {
      await (saved ? remove(product.id) : add(product.id))
    } catch (error) {
      setFailure(errorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="wishlist-control">
      <button
        type="button"
        className={`btn btn-secondary wishlist-button${showLabel ? '' : ' btn-icon'}${saved ? ' is-saved' : ''}`}
        aria-pressed={saved}
        aria-label={`${saved ? 'Remove' : 'Add'} ${product.name} ${saved ? 'from' : 'to'} wishlist`}
        disabled={saving}
        onClick={toggle}
      >
        <Icon name="heart" size={18} />
        {showLabel && (saved ? 'In your wishlist' : 'Add to wishlist')}
      </button>
      {failure && (
        <span className="field-error" role="alert">
          {failure}
        </span>
      )}
    </div>
  )
}
