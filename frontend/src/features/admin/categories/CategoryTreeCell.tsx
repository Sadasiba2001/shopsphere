import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import type { AdminCategory } from '../../../types'

interface CategoryTreeCellProps {
  category: AdminCategory
  expanded: boolean
  onToggle?: () => void
}

export function CategoryTreeCell({ category, expanded, onToggle }: CategoryTreeCellProps) {
  return (
    <div className={`category-tree-cell is-level-${category.level}`}>
      {onToggle ? (
        <button
          type="button"
          className="category-tree-toggle"
          aria-expanded={expanded}
          aria-label={`${expanded ? 'Collapse' : 'Expand'} ${category.name}`}
          onClick={onToggle}
        >
          <Icon name={expanded ? 'chevronDown' : 'chevronRight'} size={16} />
        </button>
      ) : (
        <span className="category-tree-toggle" aria-hidden="true" />
      )}
      <div>
        <Link to={`/admin/categories/${category.id}`} className="cell-primary">
          {category.name}
        </Link>
        <div className="cell-secondary">{category.slug}</div>
      </div>
    </div>
  )
}
