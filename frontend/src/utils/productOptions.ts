import type { Inventory, OrderItem, ProductOption } from '../types'

interface OptionValues {
  size: string
  color: string
}

export function optionLabel({ size, color }: OptionValues): string {
  return [color, size].filter(Boolean).join(', ')
}

export function optionKey({ size, color }: OptionValues): string {
  return `${color}|${size}`
}

export function withOption(name: string, option: OptionValues): string {
  const label = optionLabel(option)
  return label ? `${name} (${label})` : name
}

export function orderItemName(item: OrderItem): string {
  return withOption(item.product_name, item)
}

export function inventoryOptionLabel({ variant }: Pick<Inventory, 'variant'>): string {
  return variant.label || (variant.is_active ? '' : 'No size or colour')
}

export function inventoryPath(section: '/seller' | '/admin', inventory: Pick<Inventory, 'product' | 'variant'>): string {
  const productPath = `${section}/inventory/${inventory.product.id}`
  return inventoryOptionLabel(inventory) ? `${productPath}/options/${inventory.variant.id}` : productPath
}

export function optionsFor(options: ProductOption[], choice: Partial<OptionValues>): ProductOption[] {
  return options.filter(
    (option) =>
      (choice.size === undefined || option.size === choice.size) &&
      (choice.color === undefined || option.color === choice.color),
  )
}
