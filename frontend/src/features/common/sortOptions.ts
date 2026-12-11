import type {
  AmountOrdering,
  CodeOrdering,
  DateOrdering,
  InventoryOrdering,
  NameOrdering,
  ProductOrdering,
  RatingOrdering,
} from '../../types'
import type { SortOption } from '../../utils/queryParams'

export const DATE_SORT_OPTIONS: SortOption<DateOrdering>[] = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
]

const NAME_OPTIONS: SortOption<'name' | '-name'>[] = [
  { value: 'name', label: 'Name A–Z' },
  { value: '-name', label: 'Name Z–A' },
]

const QUANTITY_OPTIONS: SortOption<'quantity' | '-quantity'>[] = [
  { value: 'quantity', label: 'Stock: low to high' },
  { value: '-quantity', label: 'Stock: high to low' },
]

export const NAME_SORT_OPTIONS: SortOption<NameOrdering>[] = [...DATE_SORT_OPTIONS, ...NAME_OPTIONS]

export const CATEGORY_SORT_OPTIONS: SortOption<NameOrdering>[] = [...NAME_OPTIONS, ...DATE_SORT_OPTIONS]

export const PRODUCT_SORT_OPTIONS: SortOption<ProductOrdering>[] = [
  ...NAME_SORT_OPTIONS,
  { value: 'price', label: 'Price: low to high' },
  { value: '-price', label: 'Price: high to low' },
]

export const INVENTORY_SORT_OPTIONS: SortOption<InventoryOrdering>[] = [...NAME_SORT_OPTIONS, ...QUANTITY_OPTIONS]

export const LOW_STOCK_SORT_OPTIONS: SortOption<InventoryOrdering>[] = [...QUANTITY_OPTIONS, ...NAME_SORT_OPTIONS]

export const AMOUNT_SORT_OPTIONS: SortOption<AmountOrdering>[] = [
  ...DATE_SORT_OPTIONS,
  { value: 'amount', label: 'Amount: low to high' },
  { value: '-amount', label: 'Amount: high to low' },
]

export const RATING_SORT_OPTIONS: SortOption<RatingOrdering>[] = [
  ...DATE_SORT_OPTIONS,
  { value: '-rating', label: 'Rating: high to low' },
  { value: 'rating', label: 'Rating: low to high' },
]

export const CODE_SORT_OPTIONS: SortOption<CodeOrdering>[] = [
  ...DATE_SORT_OPTIONS,
  { value: 'code', label: 'Code A–Z' },
  { value: '-code', label: 'Code Z–A' },
]
