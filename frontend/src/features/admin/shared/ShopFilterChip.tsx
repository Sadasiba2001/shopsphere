import { useCallback } from 'react'

import { FilterChip } from '../../../components/common/FilterChip'
import { useAsync } from '../../../hooks/useAsync'
import { getShop } from '../../../services/adminShopService'

interface ShopFilterChipProps {
  shopId: number
  onClear: () => void
}

export function ShopFilterChip({ shopId, onClear }: ShopFilterChipProps) {
  const loadShop = useCallback(() => getShop(shopId), [shopId])
  const { data: shop } = useAsync(loadShop)
  return <FilterChip label={`Shop: ${shop?.name ?? `#${shopId}`}`} onClear={onClear} />
}
