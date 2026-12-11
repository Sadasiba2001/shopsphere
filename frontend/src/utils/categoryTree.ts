import type { AdminCategory, Category, CategoryPathStep, NameOrdering } from '../types'

export const MAX_CATEGORY_LEVEL = 3

export const UNASSIGNED_LABEL = 'Unassigned'

const PATH_SEPARATOR = ' › '

const LEVEL_LABELS: Record<number, string> = { 1: 'Main category', 2: 'Subcategory', 3: 'Third level' }

export function levelLabel(level: number): string {
  return LEVEL_LABELS[level] ?? `Level ${level}`
}

export function pathLabel(names: string[]): string {
  return names.join(PATH_SEPARATOR)
}

export function categoryPathLabel(category: { path: CategoryPathStep[] }): string {
  return pathLabel(category.path.map((step) => step.name))
}

export function productCategoryLabel(category: Category | null): string {
  return category ? categoryPathLabel(category) : UNASSIGNED_LABEL
}

export function adminCategoryLabel(category: AdminCategory): string {
  return category.is_visible ? categoryPathLabel(category) : `${categoryPathLabel(category)} (inactive)`
}

export function isDescendantOf(category: Category, ancestorId: number): boolean {
  return category.id !== ancestorId && category.path.some((step) => step.id === ancestorId)
}

export function mainCategories<T extends Category>(categories: T[]): T[] {
  return categories.filter((category) => category.level === 1)
}

export function groupByMainCategory<T extends Category>(categories: T[]): T[][] {
  const groups = new Map<number, T[]>()
  categories.forEach((category) => {
    const mainId = category.path[0].id
    groups.set(mainId, [...(groups.get(mainId) ?? []), category])
  })
  return Array.from(groups.values())
}

export function subtreeHeight(categories: Category[], category: Category | undefined): number {
  if (!category) {
    return 1
  }
  const levels = categories.filter((option) => isDescendantOf(option, category.id)).map((option) => option.level)
  return Math.max(category.level, ...levels) - category.level + 1
}

export function parentOptions(categories: AdminCategory[], category: AdminCategory | undefined): AdminCategory[] {
  const height = subtreeHeight(categories, category)
  return categories.filter(
    (option) =>
      option.level + height <= MAX_CATEGORY_LEVEL &&
      option.id !== category?.id &&
      !(category && isDescendantOf(option, category.id)),
  )
}

export function holdsProducts(category: AdminCategory): boolean {
  return category.is_leaf && category.product_count > 0
}

export function withAncestors<T extends Category>(categories: T[], matches: (category: T) => boolean): T[] {
  const ids = new Set(categories.filter(matches).flatMap((category) => category.path.map((step) => step.id)))
  return categories.filter((category) => ids.has(category.id))
}

const CATEGORY_COMPARATORS: Record<NameOrdering, (first: AdminCategory, second: AdminCategory) => number> = {
  name: (first, second) => first.name.localeCompare(second.name),
  '-name': (first, second) => second.name.localeCompare(first.name),
  newest: (first, second) => Date.parse(second.created_at) - Date.parse(first.created_at),
  oldest: (first, second) => Date.parse(first.created_at) - Date.parse(second.created_at),
}

export function sortCategoryTree(categories: AdminCategory[], ordering: NameOrdering): AdminCategory[] {
  const compare = CATEGORY_COMPARATORS[ordering]
  const children = new Map<number | null, AdminCategory[]>()
  categories.forEach((category) => {
    children.set(category.parent, [...(children.get(category.parent) ?? []), category])
  })
  const branch = (parentId: number | null): AdminCategory[] =>
    (children.get(parentId) ?? []).sort(compare).flatMap((category) => [category, ...branch(category.id)])
  return branch(null)
}

export function slugPreview(name: string): string {
  return (
    name
      .normalize('NFKD')
      .replace(/[^\w\s-]/g, '')
      .trim()
      .toLowerCase()
      .replace(/[-\s]+/g, '-')
      .replace(/^[-_]+|[-_]+$/g, '') || 'category'
  )
}
