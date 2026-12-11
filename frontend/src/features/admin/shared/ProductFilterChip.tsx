import { useCallback } from 'react'

import { FilterChip } from '../../../components/common/FilterChip'
import { useAsync } from '../../../hooks/useAsync'
import { getProduct } from '../../../services/adminProductService'

interface ProductFilterChipProps {
  productId: number
  onClear: () => void
}

export function ProductFilterChip({ productId, onClear }: ProductFilterChipProps) {
  const loadProduct = useCallback(() => getProduct(productId), [productId])
  const { data: product } = useAsync(loadProduct)
  return <FilterChip label={`Product: ${product?.name ?? `#${productId}`}`} onClear={onClear} />
}
