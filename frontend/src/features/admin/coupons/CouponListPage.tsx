import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { Icon } from '../../../components/common/Icon'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Badge } from '../../../components/ui/Badge'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listCoupons } from '../../../services/adminCouponService'
import type { Coupon } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { parseBoolean, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { CODE_SORT_OPTIONS } from '../../common/sortOptions'
import { COUPON_STATE_LABELS, COUPON_STATE_TONES, describeDiscount, describeUsage } from './couponDisplay'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'is_active']

const columns: TableColumn<Coupon>[] = [
  {
    key: 'code',
    header: 'Coupon',
    render: (coupon) => (
      <>
        <Link to={`/admin/coupons/${coupon.id}`} className="cell-primary">
          {coupon.code}
        </Link>
        <div className="cell-secondary">{coupon.description}</div>
      </>
    ),
  },
  { key: 'discount', header: 'Discount', render: describeDiscount },
  { key: 'used', header: 'Used', hideOn: 'mobile', render: describeUsage },
  {
    key: 'ends',
    header: 'Ends',
    hideOn: 'tablet',
    render: (coupon) => (coupon.ends_at ? formatDateTime(coupon.ends_at) : 'No end'),
  },
  {
    key: 'state',
    header: 'Status',
    render: (coupon) => <Badge tone={COUPON_STATE_TONES[coupon.state]}>{COUPON_STATE_LABELS[coupon.state]}</Badge>,
  },
]

export function CouponListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), CODE_SORT_OPTIONS)
  const search = parseText(searchParams.get('search'))
  const isActive = parseBoolean(searchParams.get('is_active'))
  const loadCoupons = useCallback(
    () => listCoupons({ search, isActive, ordering, page, pageSize: PAGE_SIZE }),
    [search, isActive, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadCoupons)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        title="Coupons"
        actions={
          <>
            <FilterMenu label="Filter coupons" filterKeys={FILTER_KEYS}>
              <Input label="Search" name="search" defaultValue={search ?? ''} maxLength={100} placeholder="Code or description" />
              <Select label="Switched on" name="is_active" defaultValue={isActive === undefined ? '' : String(isActive)}>
                <option value="">All coupons</option>
                <option value="true">Active</option>
                <option value="false">Inactive</option>
              </Select>
            </FilterMenu>
            <SortMenu label="Sort coupons" options={CODE_SORT_OPTIONS} />
            <Link to="/admin/coupons/new" className="btn btn-primary">
              <Icon name="plus" size={18} />
              New coupon
            </Link>
          </>
        }
      />
      {loading && <PageLoader label="Loading coupons" />}
      {error && (
        <LoadError
          title="We couldn't load the coupons."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && (
        <>
          <Table
            caption="Coupons"
            columns={columns}
            rows={data.results}
            rowKey={(coupon) => coupon.id}
            emptyMessage={hasFilters ? 'No coupons match these filters.' : 'No coupons yet. Create the first one.'}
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
