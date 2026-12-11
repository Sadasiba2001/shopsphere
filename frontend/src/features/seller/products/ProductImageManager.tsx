import { useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Select } from '../../../components/ui/Input'
import { errorMessage } from '../../../services/api'
import { deleteProductImage, setMainProductImage, setProductImageColor } from '../../../services/sellerProductService'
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
  const [updatingId, setUpdatingId] = useState<number | null>(null)
  const [updateError, setUpdateError] = useState<string | null>(null)

  const colors = [...new Set(product.variants.map((option) => option.color))].filter(Boolean)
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

  const updateImage = async (image: ProductImage, update: () => Promise<void>, message: string) => {
    setUpdatingId(image.id)
    setUpdateError(null)
    try {
      await update()
      await onChanged(message)
    } catch (failure) {
      setUpdateError(errorMessage(failure))
    } finally {
      setUpdatingId(null)
    }
  }

  const handleSetMain = (image: ProductImage) =>
    updateImage(image, () => setMainProductImage(product.id, image.id), 'Main image changed.')

  const handleSetColor = (image: ProductImage, color: string) =>
    updateImage(image, () => setProductImageColor(product.id, image.id, color), 'Image colour saved.')

  return (
    <section className="card" aria-label="Product images">
      <div className="card-header">
        <h2 className="card-title">Images</h2>
        <span className="text-muted">
          {product.images.length}/{MAX_IMAGES}
        </span>
      </div>

      {updateError && (
        <div className="form-field">
          <Alert tone="error" onDismiss={() => setUpdateError(null)}>
            {updateError}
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
                  {colors.length > 0 && (
                    <Select
                      label="Shows colour"
                      value={colors.includes(image.color) ? image.color : ''}
                      disabled={updatingId !== null}
                      onChange={(event) => handleSetColor(image, event.target.value)}
                    >
                      <option value="">Any colour</option>
                      {colors.map((color) => (
                        <option key={color} value={color}>
                          {color}
                        </option>
                      ))}
                    </Select>
                  )}
                  {!image.is_primary && (
                    <Button
                      variant="secondary"
                      loading={updatingId === image.id}
                      disabled={updatingId !== null}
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
