import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAuth } from '../../../hooks/useAuth'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { addCartItem } from '../../../services/cartService'
import type { CatalogProduct, ProductOption } from '../../../types'
import { useCart } from '../cart/cartState'
import { QuantityStepper } from '../cart/QuantityStepper'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

interface AddToCartProps {
  product: CatalogProduct
  option: ProductOption | null
  choiceHint: string | null
}

export function AddToCart({ product, option, choiceHint }: AddToCartProps) {
  const { user, status } = useAuth()
  const { cart, setCart } = useCart()
  const location = useLocation()
  const [quantity, setQuantity] = useState(1)
  const [adding, setAdding] = useState(false)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  const cartLine = cart?.items.find(
    (line) => line.product.id === product.id && (!product.has_options || line.variant.id === option?.id),
  )
  const inCart = cartLine?.quantity ?? 0
  const returnState = { from: { pathname: location.pathname, search: location.search } }

  if (!product.in_stock || option?.in_stock === false) {
    return (
      <div className="add-to-cart">
        <Alert tone="warning" title="Out of stock">
          {product.in_stock
            ? `${option?.label} is sold out. Choose another option.`
            : "This product can't be added to your cart right now. Check back later."}
        </Alert>
      </div>
    )
  }

  if (status === 'loading') {
    return null
  }

  if (status === 'unauthenticated' || !user) {
    return (
      <div className="add-to-cart">
        <Link to="/login" state={returnState} className="btn btn-primary">
          <Icon name="cart" size={18} />
          Sign in to add to cart
        </Link>
        <p className="helper-text">
          New here?{' '}
          <Link to="/register" state={returnState}>
            Create an account
          </Link>
        </p>
      </div>
    )
  }

  if (user.role !== 'CUSTOMER') {
    return (
      <div className="add-to-cart">
        <Alert tone="info">
          Shopping is available with a customer account. You're signed in as a {user.role.toLowerCase()}.
        </Alert>
      </div>
    )
  }

  const handleAdd = async () => {
    if (choiceHint) {
      setFeedback({ tone: 'error', message: choiceHint })
      return
    }
    setAdding(true)
    setFeedback(null)
    try {
      const result = await addCartItem(product.id, quantity, option?.id)
      setCart(result.cart)
      setFeedback({
        tone: 'success',
        message: quantity === 1 ? 'Added 1 item to your cart.' : `Added ${quantity} items to your cart.`,
      })
      setQuantity(1)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      const stockMessage = fieldErrors.quantity?.[0]
      setFeedback({
        tone: 'error',
        message: stockMessage
          ? `${stockMessage} ${inCart > 0 ? `You already have ${inCart} in your cart. ` : ''}Try a smaller quantity.`
          : (fieldErrors.variant_id?.[0] ?? fieldErrors.product_id?.[0] ?? errorMessage(error)),
      })
    } finally {
      setAdding(false)
    }
  }

  return (
    <div className="add-to-cart">
      <div className="add-to-cart-row">
        <QuantityStepper label="Quantity" value={quantity} onChange={setQuantity} disabled={adding} />
        <Button onClick={handleAdd} loading={adding} className="add-to-cart-button">
          <Icon name="cart" size={18} />
          Add to cart
        </Button>
      </div>
      {inCart > 0 && <p className="helper-text">You have {inCart} in your cart.</p>}
      {feedback && (
        <Alert
          tone={feedback.tone}
          onDismiss={() => setFeedback(null)}
          action={
            feedback.tone === 'success' ? (
              <Link to="/cart" className="btn btn-secondary">
                View cart
              </Link>
            ) : undefined
          }
        >
          {feedback.message}
        </Alert>
      )}
    </div>
  )
}
