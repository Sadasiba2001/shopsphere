interface PaginationProps {
  page: number
  pageSize: number
  count: number
  onPageChange: (page: number) => void
}

type PageItem = number | 'gap-start' | 'gap-end'

function visiblePages(current: number, total: number): PageItem[] {
  const pages = new Set([1, total, current - 1, current, current + 1])
  const sorted = [...pages].filter((page) => page >= 1 && page <= total).sort((a, b) => a - b)
  const items: PageItem[] = []
  sorted.forEach((page, index) => {
    const previous = sorted[index - 1]
    if (previous !== undefined && page - previous > 1) {
      items.push(page < current ? 'gap-start' : 'gap-end')
    }
    items.push(page)
  })
  return items
}

export function Pagination({ page, pageSize, count, onPageChange }: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(count / pageSize))
  const firstItem = count === 0 ? 0 : (page - 1) * pageSize + 1
  const lastItem = Math.min(page * pageSize, count)

  return (
    <div className="pagination-bar">
      <p className="pagination-summary">
        Showing {firstItem}–{lastItem} of {count}
      </p>
      {totalPages > 1 && (
        <nav className="pagination" aria-label="Pagination">
          <button
            type="button"
            className="pagination-item"
            onClick={() => onPageChange(page - 1)}
            disabled={page <= 1}
          >
            Previous
          </button>
          {visiblePages(page, totalPages).map((item) =>
            typeof item === 'number' ? (
              <button
                key={item}
                type="button"
                className="pagination-item"
                onClick={() => onPageChange(item)}
                aria-current={item === page ? 'page' : undefined}
                aria-label={`Page ${item}`}
              >
                {item}
              </button>
            ) : (
              <span key={item} className="pagination-ellipsis" aria-hidden="true">
                …
              </span>
            ),
          )}
          <button
            type="button"
            className="pagination-item"
            onClick={() => onPageChange(page + 1)}
            disabled={page >= totalPages}
          >
            Next
          </button>
        </nav>
      )}
    </div>
  )
}
