import { Link } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { Icon, type IconName } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { listMyLowStock } from '../../../services/sellerInventoryService'
import { countMyProducts } from '../../../services/sellerProductService'
import type { Inventory, Paginated, Shop } from '../../../types'
import { inventoryPath } from '../../../utils/productOptions'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import { InventoryOptionLine } from '../../common/InventoryOptionLine'
import { StockBadge } from '../../common/StatusBadges'
import { useSellerShop } from '../shop/sellerShopState'

const LOW_STOCK_LIMIT = 5

interface SellerStats {
  totalProducts: number | null
  activeProducts: number | null
  outOfStock: number | null
  lowStock: Paginated<Inventory> | null
  failures: number
}

function valueOf<T>(result: PromiseSettledResult<T>): T | null {
  return result.status === 'fulfilled' ? result.value : null
}

async function loadStats(): Promise<SellerStats> {
  const results = await Promise.allSettled([
    countMyProducts(),
    countMyProducts({ isActive: true }),
    countMyProducts({ inStock: false }),
    listMyLowStock({ pageSize: LOW_STOCK_LIMIT }),
  ] as const)
  const [total, active, outOfStock, lowStock] = results
  return {
    totalProducts: valueOf(total),
    activeProducts: valueOf(active),
    outOfStock: valueOf(outOfStock),
    lowStock: valueOf(lowStock),
    failures: results.filter((result) => result.status === 'rejected').length,
  }
}

function StatCard({ label, value, icon, to }: { label: string; value: number | null; icon: IconName; to: string }) {
  return (
    <Link to={to} className="card stat-card">
      <div>
        <p className="stat-label">{label}</p>
        <p className="stat-value">{value ?? '—'}</p>
      </div>
      <span className="icon-tile">
        <Icon name={icon} />
      </span>
    </Link>
  )
}

const lowStockColumns: TableColumn<Inventory>[] = [
  {
    key: 'product',
    header: 'Product',
    render: (inventory) => (
      <>
        <Link to={inventoryPath('/seller', inventory)} className="cell-primary">
          {inventory.product.name}
        </Link>
        <InventoryOptionLine inventory={inventory} />
      </>
    ),
  },
  {
    key: 'available',
    header: 'Available',
    align: 'right',
    render: (inventory) => inventory.available_quantity,
  },
  {
    key: 'status',
    header: 'Status',
    hideOn: 'mobile',
    render: (inventory) => <StockBadge quantity={inventory.available_quantity} isLow={inventory.is_low_stock} />,
  },
]

const NEXT_STEPS: Record<Shop['approval_status'], { text: string; action: string }> = {
  DRAFT: { text: 'Complete your shop details and submit them for approval.', action: 'Finish your shop' },
  PENDING: { text: 'Your shop is being reviewed. We’ll let you sell as soon as it’s approved.', action: 'View shop' },
  APPROVED: { text: 'Your shop is live. Keep your products and stock up to date.', action: 'View shop' },
  REJECTED: { text: 'Your application was rejected. Read the reason, fix the details and resubmit.', action: 'Fix and resubmit' },
  SUSPENDED: { text: 'Your shop is suspended and hidden from customers.', action: 'See why' },
  CLOSED: { text: 'Your shop is closed and can no longer sell.', action: 'View shop' },
}

function ShopStatusCard({ shop }: { shop: Shop }) {
  const step = NEXT_STEPS[shop.approval_status]
  return (
    <section className="card">
      <div className="card-header">
        <div>
          <p className="stat-label">Your shop</p>
          <h2 className="card-title">{shop.name}</h2>
        </div>
        <ShopStatusBadge status={shop.approval_status} />
      </div>
      <div className="action-row">
        <p>{step.text}</p>
        <div className="form-actions">
          <Link to={`/seller/shop/${shop.id}`} className="btn btn-secondary">
            {step.action}
          </Link>
          {shop.can_sell && (
            <Link to="/seller/products/new" className="btn btn-primary">
              <Icon name="plus" size={18} />
              Add product
            </Link>
          )}
        </div>
      </div>
    </section>
  )
}

function GettingStarted() {
  const steps = [
    { title: 'Create your shop', text: 'Add your shop name, contact details and address.' },
    { title: 'Submit for approval', text: `A ${APP_NAME} admin reviews your details.` },
    { title: 'Add products and stock', text: 'Once approved, list products and keep stock up to date.' },
  ]
  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Get started</h2>
      </div>
      <ol className="steps">
        {steps.map((step) => (
          <li key={step.title}>
            <p className="cell-primary">{step.title}</p>
            <p className="text-muted">{step.text}</p>
          </li>
        ))}
      </ol>
      <div className="form-actions">
        <Link to="/seller/shop" className="btn btn-primary">
          Create your shop
        </Link>
      </div>
    </section>
  )
}

function ShopStats() {
  const { data, loading, reload } = useAsync(loadStats)

  if (loading) {
    return <PageLoader label="Loading your figures" />
  }
  if (!data) {
    return null
  }
  return (
    <>
      {data.failures > 0 && (
        <Alert
          tone="warning"
          title="Some figures couldn't be loaded."
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          Figures we couldn't load are shown as "—".
        </Alert>
      )}
      <section className="grid stat-grid" aria-label="Shop statistics">
        <StatCard label="Products" value={data.totalProducts} icon="package" to="/seller/products" />
        <StatCard label="Active products" value={data.activeProducts} icon="check" to="/seller/products?is_active=true" />
        <StatCard label="Out of stock" value={data.outOfStock} icon="close" to="/seller/products?in_stock=false" />
        <StatCard label="Low stock" value={data.lowStock?.count ?? null} icon="alert" to="/seller/inventory/low-stock" />
      </section>
      <section className="card">
        <div className="card-header">
          <h2 className="card-title">Running low</h2>
          {data.lowStock && data.lowStock.count > 0 && <Link to="/seller/inventory/low-stock">View all</Link>}
        </div>
        {data.lowStock ? (
          <Table
            caption="Products running low on stock"
            columns={lowStockColumns}
            rows={data.lowStock.results}
            rowKey={(inventory) => inventory.variant.id}
            emptyMessage="Nothing is running low."
          />
        ) : (
          <p className="text-muted">Low-stock products couldn't be loaded.</p>
        )}
      </section>
    </>
  )
}

export function SellerDashboardPage() {
  const { shop, status, error, reload } = useSellerShop()

  return (
    <div className="stack">
      <PageHeader title="Dashboard" />
      {status === 'loading' && <PageLoader label="Loading your shop" />}
      {status === 'error' && (
        <Alert
          tone="error"
          title="We couldn't load your shop."
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      )}
      {status === 'missing' && <GettingStarted />}
      {status === 'ready' && shop && (
        <>
          <ShopStatusCard shop={shop} />
          <ShopStats />
        </>
      )}
    </div>
  )
}
