import { useCallback } from 'react'
import { Link, Navigate, useSearchParams } from 'react-router-dom'

import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { listShops } from '../../../services/adminShopService'
import type { AdminShop, ShopStatus } from '../../../types'
import { formatDate } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { parseOrdering } from '../../../utils/queryParams'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import { isShopStatus, SHOP_STATUS_LABELS, SHOP_STATUSES } from '../../common/shopStatus'
import { NAME_SORT_OPTIONS } from '../../common/sortOptions'

const PAGE_SIZE = 20
const PENDING_APPROVALS_PATH = '/admin/shops/pending'
// Pending shops have their own page (sidebar "Pending Approvals"), so All Shops doesn't repeat them as a tab.
const ALL_SHOPS_TABS: (ShopStatus | undefined)[] = [undefined, ...SHOP_STATUSES.filter((status) => status !== 'PENDING')]

interface ShopListPageProps {
  mode: 'all' | 'pending'
}

function parsePage(value: string | null): number {
  const page = Number(value)
  return Number.isInteger(page) && page > 0 ? page : 1
}

function buildColumns(mode: ShopListPageProps['mode']): TableColumn<AdminShop>[] {
  return [
    {
      key: 'shop',
      header: 'Shop',
      render: (shop) => (
        <>
          <Link to={`/admin/shops/${shop.id}`} className="cell-primary">
            {shop.name}
          </Link>
          <div className="cell-secondary">{shop.slug}</div>
        </>
      ),
    },
    {
      key: 'seller',
      header: 'Seller',
      hideOn: 'mobile',
      render: (shop) => (
        <>
          <div className="cell-primary">{formatName(shop.owner)}</div>
          <div className="cell-secondary">{shop.owner.email}</div>
        </>
      ),
    },
    {
      key: 'location',
      header: 'Location',
      hideOn: 'tablet',
      render: (shop) => [shop.city, shop.state].filter(Boolean).join(', ') || '—',
    },
    {
      key: 'status',
      header: 'Status',
      render: (shop) => <ShopStatusBadge status={shop.approval_status} />,
    },
    {
      key: 'submitted',
      header: 'Submitted',
      hideOn: 'tablet',
      render: (shop) => formatDate(shop.submitted_at),
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (shop) => (
        <Link to={`/admin/shops/${shop.id}`} className="btn btn-secondary">
          {mode === 'pending' ? 'Review' : 'View'}
        </Link>
      ),
    },
  ]
}

function emptyMessage(mode: ShopListPageProps['mode'], status: ShopStatus | undefined): string {
  if (mode === 'pending') {
    return 'No shops are waiting for approval right now.'
  }
  return status ? `No shops with the status "${SHOP_STATUS_LABELS[status]}".` : 'No shops have been created yet.'
}

export function ShopListPage({ mode }: ShopListPageProps) {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), NAME_SORT_OPTIONS)
  const statusParam = searchParams.get('status')
  const status: ShopStatus | undefined = mode === 'pending' ? 'PENDING' : isShopStatus(statusParam) ? statusParam : undefined

  const loadShops = useCallback(
    () => listShops({ status, ordering, page, pageSize: PAGE_SIZE }),
    [status, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadShops)

  const updateParams = (changes: { status?: ShopStatus | null; page?: number }) => {
    const next = new URLSearchParams(searchParams)
    if (changes.status !== undefined) {
      if (changes.status) {
        next.set('status', changes.status)
      } else {
        next.delete('status')
      }
      next.delete('page')
    }
    if (changes.page !== undefined) {
      if (changes.page > 1) {
        next.set('page', String(changes.page))
      } else {
        next.delete('page')
      }
    }
    setSearchParams(next)
  }

  if (mode === 'all' && status === 'PENDING') {
    return <Navigate to={PENDING_APPROVALS_PATH} replace />
  }

  return (
    <div>
      <PageHeader
        title={mode === 'pending' ? 'Pending approvals' : 'All shops'}
        actions={<SortMenu label="Sort shops" options={NAME_SORT_OPTIONS} />}
      />

      {mode === 'all' && (
        <div className="tabs page-tabs" role="tablist" aria-label="Filter shops by status">
          {ALL_SHOPS_TABS.map((tabStatus) => (
            <button
              key={tabStatus ?? 'ALL'}
              type="button"
              role="tab"
              className="tab"
              aria-selected={status === tabStatus}
              onClick={() => updateParams({ status: tabStatus ?? null })}
            >
              {tabStatus ? SHOP_STATUS_LABELS[tabStatus] : 'All'}
            </button>
          ))}
        </div>
      )}

      {loading && <PageLoader label="Loading shops" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the shops."
          action={
            errorStatus === 404 && page > 1 ? (
              <Button variant="secondary" onClick={() => updateParams({ page: 1 })}>
                Go to first page
              </Button>
            ) : (
              <Button variant="secondary" onClick={reload}>
                Try again
              </Button>
            )
          }
        >
          {error}
        </Alert>
      )}

      {data && (
        <>
          <Table
            caption={mode === 'pending' ? 'Shops pending approval' : 'Shops'}
            columns={buildColumns(mode)}
            rows={data.results}
            rowKey={(shop) => shop.id}
            emptyMessage={emptyMessage(mode, status)}
          />
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}
    </div>
  )
}
