import { Button } from '../../../components/ui/Button'

interface CategorySelectionBarProps {
  count: number
  hiddenCount: number
  onDelete: () => void
  onClear: () => void
}

export function CategorySelectionBar({ count, hiddenCount, onDelete, onClear }: CategorySelectionBarProps) {
  return (
    <div className="selection-bar" role="group" aria-label="Selected categories">
      <p role="status">
        <strong>{count} selected</strong>
        {hiddenCount > 0 && <span className="text-muted"> ({hiddenCount} not shown in this view)</span>}
      </p>
      <div className="selection-bar-actions">
        <Button variant="secondary" onClick={onClear}>
          Clear selection
        </Button>
        <Button variant="danger" onClick={onDelete}>
          Delete selected
        </Button>
      </div>
    </div>
  )
}
