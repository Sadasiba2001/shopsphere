import { Icon, type IconName } from '../../../components/common/Icon'
import type { ProductStatsData, StatFilter } from './productListOptions'

interface StatCardConfig {
  key: StatFilter
  label: string
  caption: string
  icon: IconName
  tone: 'primary' | 'success' | 'neutral' | 'danger'
  value: (stats: ProductStatsData) => number | null
}

const STAT_CARDS: StatCardConfig[] = [
  { key: 'all', label: 'Total products', caption: 'Listed by sellers', icon: 'package', tone: 'primary', value: (s) => s.total },
  {
    key: 'active',
    label: 'Active',
    caption: 'Not deactivated',
    icon: 'checkCircle',
    tone: 'success',
    value: (s) => s.active,
  },
  {
    key: 'inactive',
    label: 'Inactive',
    caption: 'Hidden from customers',
    icon: 'eyeOff',
    tone: 'neutral',
    value: (s) => s.inactive,
  },
  {
    key: 'out_of_stock',
    label: 'Out of stock',
    caption: 'Needs restocking',
    icon: 'alert',
    tone: 'danger',
    value: (s) => s.outOfStock,
  },
]

interface ProductStatsProps {
  stats: ProductStatsData | null
  selected: StatFilter | null
  onSelect: (filter: StatFilter) => void
}

export function ProductStats({ stats, selected, onSelect }: ProductStatsProps) {
  return (
    <section className="product-stats" aria-label="Product statistics">
      {STAT_CARDS.map((card) => {
        const value = stats ? card.value(stats) : null
        return (
          <button
            key={card.key}
            type="button"
            className="card product-stat"
            aria-pressed={selected === card.key}
            onClick={() => onSelect(card.key)}
          >
            <span className="product-stat-text">
              <span className="product-stat-label">{card.label}</span>
              <span className="product-stat-value">{value ?? '—'}</span>
              <span className="product-stat-caption">{card.caption}</span>
            </span>
            <span className={`product-stat-icon is-${card.tone}`} aria-hidden="true">
              <Icon name={card.icon} size={20} />
            </span>
          </button>
        )
      })}
    </section>
  )
}
