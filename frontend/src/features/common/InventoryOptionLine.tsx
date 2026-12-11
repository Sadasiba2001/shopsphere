import type { Inventory } from '../../types'
import { inventoryOptionLabel } from '../../utils/productOptions'

export function InventoryOptionLine({ inventory }: { inventory: Inventory }) {
  const label = inventoryOptionLabel(inventory)
  return (
    <>
      {label && <div className="cell-secondary">{label}</div>}
      <div className="cell-secondary">SKU {inventory.product.sku}</div>
    </>
  )
}
