import { useState } from 'react'
import { Link } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { errorMessage } from '../../../services/api'
import { removeProductOption, setProductOptionActive, type ProductResult } from '../../../services/sellerProductService'
import type { ManagedProduct, ManagedProductOption } from '../../../types'
import { ColorSwatch } from '../../common/ColorSwatch'
import { ActiveBadge, StockBadge } from '../../common/StatusBadges'
import { AddOptionsDialog } from './AddOptionsDialog'

interface ProductOptionsCardProps {
  product: ManagedProduct
  canManage: boolean
  onChanged: (result: ProductResult) => void
}

export function ProductOptionsCard({ product, canManage, onChanged }: ProductOptionsCardProps) {
  const [adding, setAdding] = useState(false)
  const [removing, setRemoving] = useState<ManagedProductOption | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const run = async (option: ManagedProductOption, action: () => Promise<ProductResult>) => {
    setBusyId(option.id)
    setError(null)
    try {
      onChanged(await action())
      setRemoving(null)
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="card" aria-label="Sizes and colours">
      <div className="card-header">
        <h2 className="card-title">Sizes and colours</h2>
        {canManage && (
          <Button variant="secondary" onClick={() => setAdding(true)}>
            Add options
          </Button>
        )}
      </div>

      {error && !removing && (
        <div className="form-field">
          <Alert tone="error" onDismiss={() => setError(null)}>
            {error}
          </Alert>
        </div>
      )}

      {product.variants.length === 0 ? (
        <p className="text-muted">No sizes or colours. Customers buy this product without choosing an option.</p>
      ) : (
        <ul className="option-list">
          {product.variants.map((option) => (
            <li key={option.id}>
              <div className="option-list-name">
                {option.color && <ColorSwatch swatch={option.swatch} />}
                <Link to={`/seller/inventory/${product.id}/options/${option.id}`} className="cell-primary">
                  {option.label}
                </Link>
                {option.is_active ? (
                  <StockBadge quantity={option.available_quantity} />
                ) : (
                  <ActiveBadge active={false} inactiveLabel="Turned off" />
                )}
              </div>
              <span className="cell-secondary">{option.available_quantity} in stock</span>
              {canManage && (
                <div className="table-actions">
                  <button
                    type="button"
                    className="link-button"
                    disabled={busyId !== null}
                    aria-label={`Turn ${option.is_active ? 'off' : 'on'} ${option.label}`}
                    onClick={() => run(option, () => setProductOptionActive(product.id, option.id, !option.is_active))}
                  >
                    {option.is_active ? 'Turn off' : 'Turn on'}
                  </button>
                  <button
                    type="button"
                    className="link-button link-button-danger"
                    disabled={busyId !== null}
                    aria-label={`Remove ${option.label}`}
                    onClick={() => {
                      setError(null)
                      setRemoving(option)
                    }}
                  >
                    Remove
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      {adding && (
        <AddOptionsDialog
          product={product}
          onAdded={(result) => {
            setAdding(false)
            onChanged(result)
          }}
          onClose={() => setAdding(false)}
        />
      )}

      {removing && (
        <ConfirmDialog
          title={`Remove ${removing.label}`}
          message="Customers won't be able to buy this option. If it has orders or stock history, it is turned off instead so its records are kept."
          confirmLabel="Remove option"
          confirmVariant="danger"
          submitting={busyId !== null}
          error={error}
          onConfirm={() => run(removing, () => removeProductOption(product.id, removing.id))}
          onCancel={() => {
            if (busyId === null) {
              setRemoving(null)
              setError(null)
            }
          }}
        />
      )}
    </section>
  )
}
