import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { clearCart, getCart, removeCartItem, updateCartItem, type CartResult } from '../../../services/cartService'
import type { Cart, CartLine } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { withOption } from '../../../utils/productOptions'
import { ProductThumb } from '../../common/ProductThumb'
import { CartSummary } from './CartSummary'
import { useCart } from './cartState'
import { QuantityStepper } from './QuantityStepper'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

export function CartPage() {
  const { setCart } = useCart()
  const loadCart = useCallback(
    () =>
      getCart().then((cart) => {
        setCart(cart)
        return cart
      }),
    [setCart],
  )
  const { data: cart, error, loading, reload, setData } = useAsync(loadCart)
  const [pending, setPending] = useState<number | 'clear' | null>(null)
  const [lineErrors, setLineErrors] = useState<Record<number, string>>({})
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [confirmingClear, setConfirmingClear] = useState(false)
  const [clearError, setClearError] = useState<string | null>(null)

  const applyCart = (nextCart: Cart) => {
    setData(nextCart)
    setCart(nextCart)
  }

  const refreshQuietly = () => {
    getCart().then(applyCart, () => undefined)
  }

  const runLineChange = async (line: CartLine, change: () => Promise<CartResult>, successMessage?: string) => {
    setPending(line.id)
    setFeedback(null)
    setLineErrors((current) => {
      const next = { ...current }
      delete next[line.id]
      return next
    })
    try {
      const result = await change()
      applyCart(result.cart)
      if (successMessage) {
        setFeedback({ tone: 'success', message: successMessage })
      }
    } catch (changeError) {
      const fieldErrors = fieldErrorsOf(changeError)
      setLineErrors((current) => ({
        ...current,
        [line.id]: fieldErrors.quantity?.[0] ?? fieldErrors.product_id?.[0] ?? errorMessage(changeError),
      }))
      refreshQuietly()
    } finally {
      setPending(null)
    }
  }

  const handleClear = async () => {
    setPending('clear')
    setClearError(null)
    try {
      const result = await clearCart()
      applyCart(result.cart)
      setLineErrors({})
      setConfirmingClear(false)
      setFeedback({ tone: 'success', message: result.message })
    } catch (clearFailure) {
      setClearError(errorMessage(clearFailure))
    } finally {
      setPending(null)
    }
  }

  const header = <PageHeader title="Your cart" />

  if (loading) {
    return (
      <div className="store-page">
        {header}
        <PageLoader label="Loading your cart" />
      </div>
    )
  }

  if (error || !cart) {
    return (
      <div className="store-page">
        {header}
        <Alert
          tone="error"
          title="We couldn't load your cart."
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      </div>
    )
  }

  if (cart.items.length === 0) {
    return (
      <div className="store-page">
        {header}
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.message}
          </Alert>
        )}
        <div className="card empty-state">
          <Icon name="cart" size={32} />
          <h2 className="card-title">Your cart is empty</h2>
          <p>Find something you like and add it to your cart.</p>
          <Link to="/products" className="btn btn-primary">
            Browse products
          </Link>
        </div>
      </div>
    )
  }

  const busy = pending !== null

  return (
    <div className="store-page">
      <PageHeader
        title="Your cart"
        actions={
          <Button
            variant="secondary"
            onClick={() => {
              setClearError(null)
              setConfirmingClear(true)
            }}
            disabled={busy}
          >
            <Icon name="trash" size={18} />
            Clear cart
          </Button>
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {cart.has_issues && (
        <Alert tone="warning" title="Some items need your attention">
          Items that are unavailable or short on stock aren't included in your total. Update or remove them to check out.
        </Alert>
      )}

      <div className="cart-layout">
        <section className="card" aria-label="Cart items">
          <ul className="cart-lines">
            {cart.items.map((line) => {
              const linePending = pending === line.id
              const lineError = lineErrors[line.id]
              return (
                <li key={line.id} className={`cart-line${line.is_available ? '' : ' has-problem'}`}>
                  <Link to={`/products/${line.product.slug}`} className="cart-line-media" tabIndex={-1} aria-hidden="true">
                    <ProductThumb src={line.thumbnail} alt="" />
                  </Link>
                  <div className="cart-line-info">
                    <Link to={`/products/${line.product.slug}`} className="cell-primary">
                      {line.product.name}
                    </Link>
                    {line.variant.label && <p className="cell-secondary">{line.variant.label}</p>}
                    <p className="cell-secondary">
                      Sold by <Link to={`/shops/${line.product.shop.slug}`}>{line.product.shop.name}</Link>
                    </p>
                    <p className="cart-line-price">
                      {formatCurrency(line.unit_price)} each
                      {line.original_unit_price !== line.unit_price && (
                        <span className="price-original">{formatCurrency(line.original_unit_price)}</span>
                      )}
                    </p>
                    {line.problem && (
                      <p className="cart-line-problem">
                        <Icon name="alert" size={16} />
                        {line.problem}
                      </p>
                    )}
                    {lineError && (
                      <p className="field-error" role="alert">
                        {lineError}
                      </p>
                    )}
                  </div>
                  <div className="cart-line-controls">
                    <QuantityStepper
                      label={`Quantity of ${withOption(line.product.name, line.variant)}`}
                      hideLabel
                      value={line.quantity}
                      disabled={busy || line.status === 'UNAVAILABLE' || line.status === 'OPTION_UNAVAILABLE'}
                      onChange={(quantity) => runLineChange(line, () => updateCartItem(line.id, quantity))}
                    />
                    <button
                      type="button"
                      className="link-button"
                      disabled={busy}
                      onClick={() =>
                        runLineChange(line, () => removeCartItem(line.id), `${withOption(line.product.name, line.variant)} was removed from your cart.`)
                      }
                    >
                      {linePending ? 'Updating…' : 'Remove'}
                    </button>
                  </div>
                  <div className="cart-line-total">
                    {line.is_available ? (
                      formatCurrency(line.item_total)
                    ) : (
                      <span className="helper-text">Not included</span>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </section>

        <CartSummary totals={cart}>
          {cart.has_issues || cart.item_count === 0 ? (
            <Button className="btn-block" disabled>
              Proceed to checkout
            </Button>
          ) : (
            <Link to="/checkout" className="btn btn-primary btn-block">
              Proceed to checkout
            </Link>
          )}
          <Link to="/products" className="btn btn-secondary btn-block">
            Continue shopping
          </Link>
        </CartSummary>
      </div>

      {confirmingClear && (
        <ConfirmDialog
          title="Clear your cart?"
          message="All items will be removed from your cart. This can't be undone."
          confirmLabel="Clear cart"
          confirmVariant="danger"
          submitting={pending === 'clear'}
          error={clearError}
          onConfirm={handleClear}
          onCancel={() => {
            if (pending !== 'clear') {
              setConfirmingClear(false)
            }
          }}
        />
      )}
    </div>
  )
}
