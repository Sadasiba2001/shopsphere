export function AvailabilityBadge({ inStock }: { inStock: boolean }) {
  return (
    <span className={`badge ${inStock ? 'badge-stock-high' : 'badge-stock-out'}`}>
      {inStock ? 'In stock' : 'Out of stock'}
    </span>
  )
}
