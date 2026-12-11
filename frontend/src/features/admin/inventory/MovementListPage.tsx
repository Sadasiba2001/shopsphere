import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMovements } from '../../../services/adminInventoryService'
import { parseId, parseOption, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { DATE_SORT_OPTIONS } from '../../common/sortOptions'
import { ProductFilterChip } from '../shared/ProductFilterChip'
import { ShopFilterChip } from '../shared/ShopFilterChip'
import { MovementFilterFields } from '../../common/MovementFilterFields'
import { movementColumns } from './movementColumns'
import { DATE_PATTERN, MOVEMENT_TYPES, movementDateErrors, movementDateRange } from '../../common/movementTypes'

const PAGE_SIZE = 20
const FILTER_KEYS = ['movement_type', 'date_from', 'date_to', 'reference']
const columns = movementColumns({ showProduct: true })

export function MovementListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), DATE_SORT_OPTIONS)
  const movementType = parseOption(searchParams.get('movement_type'), MOVEMENT_TYPES)
  const reference = parseText(searchParams.get('reference'))
  const shop = parseId(searchParams.get('shop'))
  const product = parseId(searchParams.get('product'))
  const rawFrom = searchParams.get('date_from')
  const rawTo = searchParams.get('date_to')
  const { dateFrom, dateTo } = movementDateRange(
    rawFrom && DATE_PATTERN.test(rawFrom) ? rawFrom : undefined,
    rawTo && DATE_PATTERN.test(rawTo) ? rawTo : undefined,
  )

  const loadMovements = useCallback(
    () => listMovements({
        movementType,
        dateFrom,
        dateTo,
        reference,
        shop,
        product,
        ordering,
        page,
        pageSize: PAGE_SIZE,
      }),
    [movementType, dateFrom, dateTo, reference, shop, product, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadMovements)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/inventory">Inventory</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">Stock movements</span>
          </>
        }
        title="Stock movements"
        actions={
          <>
            <FilterMenu label="Filter stock movements" filterKeys={FILTER_KEYS} validate={movementDateErrors}>
              {(errors) => (
                <>
                  <Input
                    label="Reference"
                    name="reference"
                    defaultValue={reference ?? ''}
                    maxLength={64}
                    placeholder="Exact reference"
                  />
                  <MovementFilterFields
                    movementType={movementType}
                    dateFrom={rawFrom ?? undefined}
                    dateTo={rawTo ?? undefined}
                    dateError={errors.date_to}
                  />
                </>
              )}
            </FilterMenu>
            <SortMenu label="Sort stock movements" options={DATE_SORT_OPTIONS} />
          </>
        }
      />

      {(shop || product) && (
        <div className="filter-chips">
          {shop && <ShopFilterChip shopId={shop} onClear={() => updateParams({ shop: null })} />}
          {product && <ProductFilterChip productId={product} onClear={() => updateParams({ product: null })} />}
        </div>
      )}

      {loading && <PageLoader label="Loading stock movements" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the stock movements."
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
            caption="Stock movements"
            columns={columns}
            rows={data.results}
            rowKey={(movement) => movement.id}
            emptyMessage={hasFilters || shop || product ? 'No stock movements match these filters.' : 'No stock movements yet.'}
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
