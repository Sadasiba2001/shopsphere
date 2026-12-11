import { useCallback, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { TextArea } from '../../../components/ui/Input'
import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { listAddresses } from '../../../services/addressService'
import { ApiError, errorMessage, fieldErrorsOf } from '../../../services/api'
import { getCart } from '../../../services/cartService'
import { previewCheckout } from '../../../services/checkoutService'
import { placeOrder } from '../../../services/orderService'
import type { Address, CheckoutPreview } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { ProductThumb } from '../../common/ProductThumb'
import { AddressFormDialog } from '../account/AddressFormDialog'
import { AddressSummary } from '../account/AddressSummary'
import { CartSummary } from '../cart/CartSummary'
import { useCart } from '../cart/cartState'
import { CouponForm } from './CouponForm'

const ADDRESS_LIMIT = 100
const NOTES_MAX_LENGTH = 500

interface PlaceOrderFormProps {
  addressId: number
  total: string
  couponCode: string
  onStale: () => void
}

function PlaceOrderForm({ addressId, total, couponCode, onStale }: PlaceOrderFormProps) {
  const navigate = useNavigate()
  const { setCart } = useCart()
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [failure, setFailure] = useState<{ message: string; stale: boolean } | null>(null)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setFailure(null)
    try {
      const result = await placeOrder({
        addressId,
        customerNotes: notes.trim(),
        expectedTotal: total,
        couponCode,
      })
      getCart().then(setCart, () => undefined)
      navigate(`/my-orders/${result.order.id}/payment`, { state: { placedMessage: result.message } })
    } catch (placeFailure) {
      const stale = placeFailure instanceof ApiError && [400, 404, 409].includes(placeFailure.status)
      setFailure({ message: errorMessage(placeFailure), stale })
      setSubmitting(false)
    }
  }

  return (
    <form className="stack stack-sm" onSubmit={handleSubmit} noValidate>
      <TextArea
        label="Delivery notes (optional)"
        rows={2}
        value={notes}
        maxLength={NOTES_MAX_LENGTH}
        onChange={(event) => setNotes(event.target.value)}
        helperText={`${notes.length}/${NOTES_MAX_LENGTH} characters`}
      />
      {failure && (
        <Alert
          tone="error"
          title="We couldn't place your order."
          action={
            failure.stale ? (
              <Button variant="secondary" onClick={onStale}>
                Refresh summary
              </Button>
            ) : undefined
          }
        >
          {failure.message}
        </Alert>
      )}
      <Button type="submit" className="btn-block" loading={submitting}>
        Place order
      </Button>
      <p className="cell-secondary">You'll pay securely with Razorpay on the next step.</p>
    </form>
  )
}

interface LoadedCheckout {
  preview: CheckoutPreview
  couponError: string | null
}

async function loadCheckout(addressId: number, couponCode: string): Promise<LoadedCheckout> {
  try {
    return { preview: await previewCheckout(addressId, couponCode), couponError: null }
  } catch (error) {
    const couponError = fieldErrorsOf(error).coupon_code?.[0]
    if (!couponCode || !couponError) {
      throw error
    }
    return { preview: await previewCheckout(addressId, ''), couponError }
  }
}

interface CheckoutSummaryProps {
  address: Address
  load: (addressId: number) => Promise<LoadedCheckout>
  onCouponChange: (couponCode: string) => void
  onAddressMissing: () => void
}

function CheckoutSummary({ address, load, onCouponChange, onAddressMissing }: CheckoutSummaryProps) {
  const loadPreview = useCallback(() => load(address.id), [address.id, load])
  const { data, error, errorStatus, loading, reload, setData } = useAsync(loadPreview)
  const preview = data?.preview
  const couponCode = preview?.coupon_code ?? ''

  if (loading) {
    return (
      <section className="card">
        <PageLoader label="Preparing your order summary" />
      </section>
    )
  }

  if (error || !preview) {
    const action =
      errorStatus === 409 ? (
        <Link to="/cart" className="btn btn-secondary">
          Review your cart
        </Link>
      ) : errorStatus === 400 ? (
        <Link to="/products" className="btn btn-secondary">
          Browse products
        </Link>
      ) : errorStatus === 404 ? (
        <Button variant="secondary" onClick={onAddressMissing}>
          Refresh addresses
        </Button>
      ) : (
        <Button variant="secondary" onClick={reload}>
          Try again
        </Button>
      )
    return (
      <Alert
        tone={errorStatus === 409 || errorStatus === 400 ? 'warning' : 'error'}
        title="We can't prepare checkout yet."
        action={action}
      >
        {error}
      </Alert>
    )
  }

  return (
    <div className="stack">
      <section className="card" aria-label="Items in this order">
        <div className="card-header">
          <h2 className="card-title">Items</h2>
          <Link to="/cart">Edit cart</Link>
        </div>
        <ul className="checkout-lines">
          {preview.items.map((line) => (
            <li key={line.id} className="checkout-line">
              <ProductThumb src={line.thumbnail} alt="" />
              <div className="checkout-line-info">
                <span className="cell-primary">{line.product.name}</span>
                {line.variant.label && <span className="cell-secondary">{line.variant.label}</span>}
                <span className="cell-secondary">
                  {line.quantity} × {formatCurrency(line.unit_price)}
                  {line.original_unit_price !== line.unit_price && (
                    <span className="price-original">{formatCurrency(line.original_unit_price)}</span>
                  )}
                </span>
                <span className="cell-secondary">Sold by {line.product.shop.name}</span>
              </div>
              <span className="checkout-line-total">{formatCurrency(line.item_total)}</span>
            </li>
          ))}
        </ul>
      </section>

      <CartSummary totals={preview} totalLabel="Total to pay">
        <div className="summary-address">
          <p className="form-label">Delivering to</p>
          <AddressSummary address={preview.address} showBadges={false} />
        </div>
        {data.couponError && (
          <Alert tone="warning" title="Your coupon was removed">
            {data.couponError}
          </Alert>
        )}
        <CouponForm
          addressId={address.id}
          appliedCode={couponCode}
          onChanged={(nextPreview) => {
            onCouponChange(nextPreview.coupon_code ?? '')
            setData({ preview: nextPreview, couponError: null })
          }}
        />
        <PlaceOrderForm addressId={address.id} total={preview.total} couponCode={couponCode} onStale={reload} />
        <Link to="/cart" className="btn btn-secondary btn-block">
          Back to cart
        </Link>
      </CartSummary>
    </div>
  )
}

export function CheckoutPage() {
  const { user } = useAuth()
  const loadAddresses = useCallback(() => listAddresses({ pageSize: ADDRESS_LIMIT }), [])
  const { data, error, loading, reload } = useAsync(loadAddresses)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [adding, setAdding] = useState(false)
  const couponRef = useRef('')

  const loadSummary = useCallback(async (addressId: number) => {
    const loaded = await loadCheckout(addressId, couponRef.current)
    couponRef.current = loaded.preview.coupon_code ?? ''
    return loaded
  }, [])
  const rememberCoupon = useCallback((couponCode: string) => {
    couponRef.current = couponCode
  }, [])

  const addresses = data?.results ?? []
  const selected =
    addresses.find((address) => address.id === selectedId) ??
    addresses.find((address) => address.is_default) ??
    addresses[0]

  return (
    <div className="store-page">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/cart">Cart</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">Checkout</span>
          </>
        }
        title="Checkout"
      />

      {loading && <PageLoader label="Loading your addresses" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load your addresses."
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      )}

      {data && (
        <div className="checkout-layout">
          <section className="card" aria-labelledby="delivery-address-title">
            <div className="card-header">
              <h2 id="delivery-address-title" className="card-title">
                Delivery address
              </h2>
              <Link to="/my-addresses">Manage addresses</Link>
            </div>
            {addresses.length === 0 ? (
              <div className="empty-state">
                <Icon name="mapPin" size={32} />
                <p>Add a delivery address to see your order summary.</p>
              </div>
            ) : (
              <fieldset className="address-options">
                <legend className="sr-only">Choose a delivery address</legend>
                {addresses.map((address) => (
                  <label
                    key={address.id}
                    className={`address-option${selected?.id === address.id ? ' is-selected' : ''}`}
                  >
                    <input
                      type="radio"
                      name="delivery-address"
                      value={address.id}
                      checked={selected?.id === address.id}
                      onChange={() => setSelectedId(address.id)}
                    />
                    <AddressSummary address={address} />
                  </label>
                ))}
              </fieldset>
            )}
            <Button variant="secondary" className="btn-block" onClick={() => setAdding(true)}>
              <Icon name="plus" size={18} />
              Add a new address
            </Button>
          </section>

          {selected ? (
            <CheckoutSummary
              key={selected.id}
              address={selected}
              load={loadSummary}
              onCouponChange={rememberCoupon}
              onAddressMissing={reload}
            />
          ) : (
            <section className="card empty-state">
              <p>Your order summary appears here once you add a delivery address.</p>
            </section>
          )}
        </div>
      )}

      {adding && (
        <AddressFormDialog
          address={null}
          defaultName={user ? `${user.first_name} ${user.last_name}`.trim() : ''}
          isFirstAddress={addresses.length === 0}
          onSaved={(result) => {
            setAdding(false)
            setSelectedId(result.address.id)
            reload()
          }}
          onClose={() => setAdding(false)}
        />
      )}
    </div>
  )
}
