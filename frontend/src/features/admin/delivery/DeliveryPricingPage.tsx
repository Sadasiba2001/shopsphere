import { useCallback, useState } from 'react'

import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listDeliveryPricing } from '../../../services/adminDeliveryService'
import type { DeliveryPricing } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parsePage } from '../../../utils/queryParams'
import { DeliveryPricingForm } from './DeliveryPricingForm'

const PAGE_SIZE = 10

const columns: TableColumn<DeliveryPricing>[] = [
  { key: 'date', header: 'Changed on', render: (change) => formatDateTime(change.created_at) },
  { key: 'charge', header: 'Charge', render: (change) => formatCurrency(change.charge) },
  {
    key: 'minimum',
    header: 'Free from',
    render: (change) => (change.free_delivery_minimum ? formatCurrency(change.free_delivery_minimum) : '—'),
  },
  { key: 'admin', header: 'Changed by', hideOn: 'mobile', render: (change) => change.created_by?.email ?? '—' },
]

export function DeliveryPricingPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const loadPricing = useCallback(() => listDeliveryPricing(page, PAGE_SIZE), [page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadPricing)
  const [savedMessage, setSavedMessage] = useState<string | null>(null)

  const handleSaved = (message: string) => {
    setSavedMessage(message)
    updateParams({ page: 1 })
    reload()
  }

  return (
    <div className="stack">
      <PageHeader title="Delivery charges" />

      {savedMessage && (
        <Alert tone="success" onDismiss={() => setSavedMessage(null)}>
          {savedMessage}
        </Alert>
      )}

      {loading && <PageLoader label="Loading delivery pricing" />}

      {error && (
        <LoadError
          title="We couldn't load the delivery pricing."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}

      {data && (
        <>
          {page === 1 && <DeliveryPricingForm current={data.results[0]} onSaved={handleSaved} />}
          <section aria-label="Pricing history">
            <h2 className="section-title">Pricing history</h2>
            <Table
              caption="Pricing history"
              columns={columns}
              rows={data.results}
              rowKey={(change) => change.id}
              emptyMessage="No charge is set yet, so delivery is free."
            />
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              count={data.count}
              onPageChange={(nextPage) => updateParams({ page: nextPage })}
            />
          </section>
        </>
      )}
    </div>
  )
}
