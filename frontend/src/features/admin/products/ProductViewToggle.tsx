import { Icon } from '../../../components/common/Icon'
import type { ViewMode } from './productListOptions'

interface ProductViewToggleProps {
  view: ViewMode
  onChange: (view: ViewMode) => void
}

export function ProductViewToggle({ view, onChange }: ProductViewToggleProps) {
  return (
    <div className="view-toggle" role="group" aria-label="Choose how products are shown">
      <button
        type="button"
        aria-pressed={view === 'list'}
        aria-label="List view"
        title="List view"
        onClick={() => onChange('list')}
      >
        <Icon name="list" size={18} />
      </button>
      <button
        type="button"
        aria-pressed={view === 'grid'}
        aria-label="Grid view"
        title="Grid view"
        onClick={() => onChange('grid')}
      >
        <Icon name="grid" size={18} />
      </button>
    </div>
  )
}
