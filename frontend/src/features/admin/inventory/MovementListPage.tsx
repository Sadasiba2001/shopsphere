import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterForm } from '../../../components/common/FilterForm'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMovements } from '../../../services/adminInventoryService'
import { parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { ProductFilterChip } from '../shared/ProductFilterChip'
import { ShopFilterChip } from '../shared/ShopFilterChip'
import { MovementFilterFields } from '../../common/MovementFilterFields'
import { movementColumns } from './movementColumns'
import { DATE_PATTERN, MOVEMENT_TYPES, movementDateRange } from '../../common/movementTypes'

const PAGE_SIZE = 20
const FILTER_KEYS = ['movement_type', 'date_from', 'date_to', 'reference']
const columns = movementColumns({ showProduct: true })

export function MovementListPage() {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const movementType = parseOption(searchParams.get('movement_type'), MOVEMENT_TYPES)
  const reference = parseText(searchParams.get('reference'))
  const shop = parseId(searchParams.get('shop'))
  const product = parseId(searchParams.get('product'))
  const rawFrom = searchParams.get('date_from')
  const rawTo = searchParams.get('date_to')
  const { dateFrom, dateTo, dateError } = movementDateRange(
    rawFrom && DATE_PATTERN.test(rawFrom) ? rawFrom : undefined,
    rawTo && DATE_PATTERN.test(rawTo) ? rawTo : undefined,
  )

  const loadMovements = useCallback(
    () => listMovements({ movementType, dateFrom, dateTo, reference, shop, product, page, pageSize: PAGE_SIZE }),
    [movementType, dateFrom, dateTo, reference, shop, product, page],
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
      />

      <FilterForm
        resetKey={searchParams.toString()}
        label="Filter stock movements"
        hasFilters={hasFilters}
        onApply={(values) =>
          updateParams({
            movement_type: values.movement_type,
            date_from: values.date_from,
            date_to: values.date_to,
            reference: values.reference,
          })
        }
        onClear={() => clearParams(FILTER_KEYS)}
      >
        <MovementFilterFields
          movementType={movementType}
          dateFrom={rawFrom ?? undefined}
          dateTo={rawTo ?? undefined}
          dateError={dateError}
        />
        <Input label="Reference" name="reference" defaultValue={reference ?? ''} maxLength={64} placeholder="Exact reference" />
      </FilterForm>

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
