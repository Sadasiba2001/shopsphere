import { useState } from 'react'

import { Icon } from '../../../components/common/Icon'
import type { ProductImage } from '../../../types'

interface ProductGalleryProps {
  images: ProductImage[]
  productName: string
  color?: string
}

export function ProductGallery({ images, productName, color = '' }: ProductGalleryProps) {
  const ordered = [...images].sort((first, second) => Number(second.is_primary) - Number(first.is_primary))
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const selected =
    ordered.find((image) => image.id === selectedId) ??
    ordered.find((image) => color !== '' && image.color === color) ??
    ordered[0]

  if (!selected) {
    return (
      <div className="product-gallery">
        <div className="product-gallery-main product-card-placeholder" role="img" aria-label="No image available">
          <Icon name="package" size={48} />
        </div>
      </div>
    )
  }

  return (
    <div className="product-gallery">
      <img className="product-gallery-main" src={selected.image} alt={selected.alt_text || productName} />
      {ordered.length > 1 && (
        <div className="product-gallery-thumbs" role="group" aria-label="Product images">
          {ordered.map((image, index) => (
            <button
              key={image.id}
              type="button"
              className="product-gallery-thumb"
              aria-pressed={image.id === selected.id}
              aria-label={`Show image ${index + 1} of ${ordered.length}`}
              onClick={() => setSelectedId(image.id)}
            >
              <img src={image.thumbnail} alt="" loading="lazy" />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
