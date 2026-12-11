import { Icon } from '../../components/common/Icon'

export function ProductThumb({ src, alt }: { src: string | null; alt: string }) {
  if (!src) {
    return (
      <span className="product-thumb" aria-hidden="true">
        <Icon name="package" size={20} />
      </span>
    )
  }
  return <img className="product-thumb" src={src} alt={alt} loading="lazy" />
}
