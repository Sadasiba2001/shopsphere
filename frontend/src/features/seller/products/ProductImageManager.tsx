import { useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { errorMessage } from '../../../services/api'
import { deleteProductImage, setMainProductImage } from '../../../services/sellerProductService'
import type { ManagedProduct, ProductImage } from '../../../types'
import { formatDimensions } from '../../../utils/imageFile'
import { AddImageForm } from './AddImageForm'
import { ReplaceImageDialog } from './ReplaceImageDialog'

const MAX_IMAGES = 8

interface ProductImageManagerProps {
  product: ManagedProduct
  canManage: boolean
  onChanged: (message: string) => Promise<void>
}

export function ProductImageManager({ product, canManage, onChanged }: ProductImageManagerProps) {
  const [removing, setRemoving] = useState<ProductImage | null>(null)
  const [removeError, setRemoveError] = useState<string | null>(null)
  const [removeBusy, setRemoveBusy] = useState(false)
  const [replacing, setReplacing] = useState<ProductImage | null>(null)
  const [promotingId, setPromotingId] = useState<number | null>(null)
  const [promoteError, setPromoteError] = useState<string | null>(null)

  const atLimit = product.images.length >= MAX_IMAGES

  const handleRemove = async () => {
    if (!removing) {
      return
    }
    setRemoveBusy(true)
    setRemoveError(null)
    try {
      const message = await deleteProductImage(product.id, removing.id)
      setRemoving(null)
      await onChanged(message)
    } catch (failure) {
      setRemoveError(errorMessage(failure))
    } finally {
      setRemoveBusy(false)
    }
  }

  const handleSetMain = async (image: ProductImage) => {
    setPromotingId(image.id)
    setPromoteError(null)
    try {
      await setMainProductImage(product.id, image.id)
      await onChanged('Main image changed.')
    } catch (failure) {
      setPromoteError(errorMessage(failure))
    } finally {
      setPromotingId(null)
    }
  }

  return (
    <section className="card" aria-label="Product images">
      <div className="card-header">
        <h2 className="card-title">Images</h2>
        <span className="text-muted">
          {product.images.length}/{MAX_IMAGES}
        </span>
      </div>

      {promoteError && (
        <div className="form-field">
          <Alert tone="error" onDismiss={() => setPromoteError(null)}>
            {promoteError}
          </Alert>
        </div>
      )}

      {product.images.length === 0 ? (
        <p className="text-muted">No images yet. Products with photos are easier for customers to trust.</p>
      ) : (
        <div className="image-gallery">
          {product.images.map((image) => (
            <figure key={image.id}>
              <a href={image.image} target="_blank" rel="noreferrer">
                <img src={image.thumbnail} alt={image.alt_text || product.name} loading="lazy" />
              </a>
              <figcaption>
                {image.is_primary && <strong>Main image</strong>}
                <span>{formatDimensions(image.width, image.height)}</span>
              </figcaption>
              {canManage && (
                <>
                  {!image.is_primary && (
                    <Button
                      variant="secondary"
                      loading={promotingId === image.id}
                      disabled={promotingId !== null}
                      onClick={() => handleSetMain(image)}
                    >
                      Set as main
                    </Button>
                  )}
                  <Button variant="secondary" onClick={() => setReplacing(image)}>
                    Replace
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setRemoveError(null)
                      setRemoving(image)
                    }}
                  >
                    Remove
                  </Button>
                </>
              )}
            </figure>
          ))}
        </div>
      )}

      {canManage && !atLimit && <AddImageForm productId={product.id} onUploaded={onChanged} />}

      {canManage && atLimit && (
        <p className="helper-text alert-note">You've reached the limit of {MAX_IMAGES} images. Remove one to add another.</p>
      )}

      {replacing && (
        <ReplaceImageDialog
          productId={product.id}
          imageId={replacing.id}
          onReplaced={onChanged}
          onClose={() => setReplacing(null)}
        />
      )}

      {removing && (
        <ConfirmDialog
          title="Remove image"
          message={
            removing.is_primary
              ? 'This is the main image. The oldest remaining image will become the main image.'
              : 'This image will be removed from the product.'
          }
          confirmLabel="Remove image"
          confirmVariant="danger"
          submitting={removeBusy}
          error={removeError}
          onConfirm={handleRemove}
          onCancel={() => {
            if (!removeBusy) {
              setRemoving(null)
            }
          }}
        />
      )}
    </section>
  )
}
