import { Link } from 'react-router-dom'

import { Icon, type IconName } from '../../../components/common/Icon'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { listCategories } from '../../../services/adminCategoryService'
import { listLowStock } from '../../../services/adminInventoryService'
import { countProducts } from '../../../services/adminProductService'
import { listShops } from '../../../services/adminShopService'
import type { AdminShop, Paginated } from '../../../types'
import { formatDate } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'

const RECENT_PENDING_LIMIT = 5

interface DashboardData {
  totalShops: number | null
  pendingShops: Paginated<AdminShop> | null
  approvedShops: number | null
  suspendedShops: number | null
  totalProducts: number | null
  activeProducts: number | null
  totalCategories: number | null
  lowStockItems: number | null
  failures: number
}

function valueOf<T>(result: PromiseSettledResult<T>): T | null {
  return result.status === 'fulfilled' ? result.value : null
}

async function loadDashboard(): Promise<DashboardData> {
  const results = await Promise.allSettled([
    listShops({ pageSize: 1 }),
    listShops({ status: 'PENDING', pageSize: RECENT_PENDING_LIMIT }),
    listShops({ status: 'APPROVED', pageSize: 1 }),
    listShops({ status: 'SUSPENDED', pageSize: 1 }),
    countProducts(),
    countProducts({ isActive: true }),
    listCategories({ pageSize: 1 }),
    listLowStock({ pageSize: 1 }),
  ] as const)
  const [all, pending, approved, suspended, products, activeProducts, categories, lowStock] = results
  return {
    totalShops: valueOf(all)?.count ?? null,
    pendingShops: valueOf(pending),
    approvedShops: valueOf(approved)?.count ?? null,
    suspendedShops: valueOf(suspended)?.count ?? null,
    totalProducts: valueOf(products),
    activeProducts: valueOf(activeProducts),
    totalCategories: valueOf(categories)?.count ?? null,
    lowStockItems: valueOf(lowStock)?.count ?? null,
    failures: results.filter((result) => result.status === 'rejected').length,
  }
}

interface StatCardProps {
  label: string
  value: number | null
  icon: IconName
  to?: string
}

function StatCard({ label, value, icon, to }: StatCardProps) {
  const content = (
    <>
      <div>
        <p className="stat-label">{label}</p>
        <p className="stat-value">{value ?? '—'}</p>
      </div>
      <span className="icon-tile">
        <Icon name={icon} />
      </span>
    </>
  )
  return to ? (
    <Link to={to} className="card stat-card">
      {content}
    </Link>
  ) : (
    <div className="card stat-card">{content}</div>
  )
}

const pendingColumns: TableColumn<AdminShop>[] = [
  {
    key: 'shop',
    header: 'Shop',
    render: (shop) => (
      <>
        <Link to={`/admin/shops/${shop.id}`} className="cell-primary">
          {shop.name}
        </Link>
        <div className="cell-secondary">{formatName(shop.owner)}</div>
      </>
    ),
  },
  {
    key: 'submitted',
    header: 'Submitted',
    hideOn: 'mobile',
    render: (shop) => formatDate(shop.submitted_at),
  },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (shop) => (
      <Link to={`/admin/shops/${shop.id}`} className="btn btn-secondary">
        Review
      </Link>
    ),
  },
]

const QUICK_LINKS: { label: string; to: string; icon: IconName }[] = [
  { label: 'Review pending approvals', to: '/admin/shops/pending', icon: 'clock' },
  { label: 'Browse all shops', to: '/admin/shops', icon: 'store' },
  { label: 'Manage products', to: '/admin/products', icon: 'package' },
  { label: 'Restock low-stock items', to: '/admin/inventory/low-stock', icon: 'alert' },
  { label: 'Review stock movements', to: '/admin/inventory/movements', icon: 'history' },
  { label: 'Profile and password', to: '/admin/profile', icon: 'user' },
]

export function AdminDashboardPage() {
  const { data, loading, reload } = useAsync(loadDashboard)

  return (
    <div className="stack">
      <div className="page-intro">
        <div className="page-header">
          <div>
            <h1 className="page-title">Dashboard</h1>
          </div>
        </div>
      </div>

      {loading && <PageLoader label="Loading dashboard" />}

      {data && (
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

          <section className="grid stat-grid" aria-label="Platform statistics">
            <StatCard label="Total shops" value={data.totalShops} icon="store" to="/admin/shops" />
            <StatCard
              label="Pending approvals"
              value={data.pendingShops?.count ?? null}
              icon="clock"
              to="/admin/shops/pending"
            />
            <StatCard label="Approved shops" value={data.approvedShops} icon="check" to="/admin/shops?status=APPROVED" />
            <StatCard
              label="Suspended shops"
              value={data.suspendedShops}
              icon="close"
              to="/admin/shops?status=SUSPENDED"
            />
            <StatCard label="Total products" value={data.totalProducts} icon="package" to="/admin/products" />
            <StatCard
              label="Active products"
              value={data.activeProducts}
              icon="check"
              to="/admin/products?is_active=true"
            />
            <StatCard label="Categories" value={data.totalCategories} icon="tag" to="/admin/categories" />
            <StatCard label="Low-stock items" value={data.lowStockItems} icon="alert" to="/admin/inventory/low-stock" />
          </section>

          <div className="grid content-grid">
            <section className="card">
              <div className="card-header">
                <h2 className="card-title">Waiting for approval</h2>
                <Link to="/admin/shops/pending">View all</Link>
              </div>
              {data.pendingShops ? (
                <Table
                  caption="Shops waiting for approval"
                  columns={pendingColumns}
                  rows={data.pendingShops.results}
                  rowKey={(shop) => shop.id}
                  emptyMessage="No shops are waiting for approval right now."
                />
              ) : (
                <p className="text-muted">Pending shops couldn't be loaded.</p>
              )}
            </section>

            <section className="card">
              <div className="card-header">
                <h2 className="card-title">Quick links</h2>
              </div>
              <div className="quick-links">
                {QUICK_LINKS.map((link) => (
                  <Link key={link.to} to={link.to} className="quick-link">
                    <span className="icon-tile">
                      <Icon name={link.icon} />
                    </span>
                    {link.label}
                    <span className="quick-link-arrow">
                      <Icon name="chevronRight" size={18} />
                    </span>
                  </Link>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  )
}
