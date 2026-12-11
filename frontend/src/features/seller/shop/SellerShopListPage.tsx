import { useState } from 'react'
import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import type { ShopResult } from '../../../services/sellerShopService'
import type { Shop } from '../../../types'
import { formatDate } from '../../../utils/formatDate'
import { ShopStatusBadge } from '../../common/ShopStatusBadge'
import { ShopForm } from './ShopForm'
import { useSellerShop } from './sellerShopState'

const columns: TableColumn<Shop>[] = [
  {
    key: 'shop',
    header: 'Shop',
    render: (shop) => (
      <>
        <Link to={`/seller/shop/${shop.id}`} className="cell-primary">
          {shop.name}
        </Link>
        <div className="cell-secondary">{shop.slug}</div>
      </>
    ),
  },
  {
    key: 'contact',
    header: 'Contact',
    hideOn: 'mobile',
    render: (shop) =>
      shop.business_email || shop.business_phone ? (
        <>
          <div>{shop.business_email}</div>
          <div className="cell-secondary">{shop.business_phone}</div>
        </>
      ) : (
        '—'
      ),
  },
  {
    key: 'location',
    header: 'Location',
    hideOn: 'mobile',
    render: (shop) => [shop.city, shop.state].filter(Boolean).join(', ') || '—',
  },
  {
    key: 'status',
    header: 'Status',
    render: (shop) => <ShopStatusBadge status={shop.approval_status} />,
  },
  {
    key: 'created',
    header: 'Created',
    render: (shop) => <span className="text-nowrap">{formatDate(shop.created_at)}</span>,
  },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (shop) => (
      <Link to={`/seller/shop/${shop.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function SellerShopListPage() {
  const { shop, status, error, reload, setShop } = useSellerShop()
  const [adding, setAdding] = useState(false)
  const [created, setCreated] = useState<string | null>(null)

  const handleCreated = (result: ShopResult) => {
    setShop(result.shop)
    setCreated(result.message)
    setAdding(false)
  }

  if (status === 'loading') {
    return <PageLoader label="Loading your shop" />
  }

  if (status === 'error') {
    return (
      <LoadError title="We couldn't load your shop." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  return (
    <div className="stack">
      <PageHeader
        title="My Shop"
        description={shop && 'Each seller account can have one shop.'}
        actions={
          <Button onClick={() => setAdding(true)} disabled={shop !== null}>
            <Icon name="plus" size={18} />
            Add new shop
          </Button>
        }
      />

      {created && (
        <Alert tone="success" onDismiss={() => setCreated(null)}>
          {created} Open it to check the details and submit it for approval.
        </Alert>
      )}

      {shop ? (
        <Table caption="Your shops" columns={columns} rows={[shop]} rowKey={(row) => row.id} />
      ) : (
        <div className="card empty-state">
          <span className="icon-tile">
            <Icon name="store" />
          </span>
          <h2 className="card-title">No shop yet</h2>
          <p>Add your shop and get it approved to start selling.</p>
        </div>
      )}

      {adding && <ShopForm shop={null} dialogTitle="Add new shop" onSaved={handleCreated} onCancel={() => setAdding(false)} />}
    </div>
  )
}
