import type { AdminCategory } from '../../../types'

function totalOf(categories: AdminCategory[], count: (category: AdminCategory) => number): number {
  return categories.reduce((total, category) => total + count(category), 0)
}

export function CategoryDeletionImpact({ categories }: { categories: AdminCategory[] }) {
  const leaves = categories.filter((category) => category.is_leaf)
  const productCount = totalOf(leaves, (category) => category.product_count)
  const revealedCount = totalOf(
    leaves.filter((category) => !category.is_visible),
    (category) => category.available_product_count,
  )

  if (productCount === 0) {
    return <p>No products are assigned to {categories.length === 1 ? 'it' : 'them'}.</p>
  }
  return (
    <>
      <p>
        <strong>{productCount === 1 ? '1 product' : `${productCount} products`}</strong> will be kept and become
        unassigned. Sellers can choose a new category later.
      </p>
      {revealedCount > 0 && (
        <p>
          {revealedCount === 1 ? '1 product that is' : `${revealedCount} products that are`} hidden by an inactive
          category will become visible to customers.
        </p>
      )}
    </>
  )
}
