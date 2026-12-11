import { useCallback, useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { deleteAddress, listAddresses, setDefaultAddress, type AddressResult } from '../../../services/addressService'
import { errorMessage } from '../../../services/api'
import type { Address } from '../../../types'
import { parsePage } from '../../../utils/queryParams'
import { AddressFormDialog } from './AddressFormDialog'
import { AddressSummary } from './AddressSummary'

const PAGE_SIZE = 20

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

export function AddressesPage() {
  const { user } = useAuth()
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const loadAddresses = useCallback(() => listAddresses({ page, pageSize: PAGE_SIZE }), [page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadAddresses)
  const [editing, setEditing] = useState<Address | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Address | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  const handleSaved = (result: AddressResult) => {
    setEditing(null)
    setFeedback({ tone: 'success', message: result.message })
    reload()
  }

  const handleSetDefault = async (address: Address) => {
    setBusyId(address.id)
    setFeedback(null)
    try {
      const result = await setDefaultAddress(address.id)
      setFeedback({ tone: 'success', message: result.message })
      reload()
    } catch (defaultError) {
      setFeedback({ tone: 'error', message: errorMessage(defaultError) })
    } finally {
      setBusyId(null)
    }
  }

  const handleDelete = async () => {
    if (!deleting) {
      return
    }
    setBusyId(deleting.id)
    setDeleteError(null)
    try {
      const message = await deleteAddress(deleting.id)
      setDeleting(null)
      setFeedback({ tone: 'success', message })
      if (data && data.results.length === 1 && page > 1) {
        updateParams({ page: page - 1 })
      } else {
        reload()
      }
    } catch (deleteFailure) {
      setDeleteError(errorMessage(deleteFailure))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        title="My addresses"
        actions={
          <Button onClick={() => setEditing('new')}>
            <Icon name="plus" size={18} />
            Add address
          </Button>
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      {loading && <PageLoader label="Loading your addresses" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load your addresses."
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

      {data && data.count === 0 && (
        <div className="card empty-state">
          <Icon name="mapPin" size={32} />
          <h2 className="card-title">No saved addresses yet</h2>
          <p>Add a delivery address and it'll be ready for checkout.</p>
          <Button onClick={() => setEditing('new')}>
            <Icon name="plus" size={18} />
            Add address
          </Button>
        </div>
      )}

      {data && data.count > 0 && (
        <>
          <ul className="address-grid">
            {data.results.map((address) => (
              <li key={address.id} className={`card address-card${address.is_default ? ' is-default' : ''}`}>
                <AddressSummary address={address} />
                <div className="address-card-actions">
                  <Button variant="secondary" onClick={() => setEditing(address)} disabled={busyId !== null}>
                    Edit
                  </Button>
                  {!address.is_default && (
                    <Button
                      variant="secondary"
                      onClick={() => handleSetDefault(address)}
                      loading={busyId === address.id && !deleting}
                      disabled={busyId !== null}
                    >
                      Set as default
                    </Button>
                  )}
                  <button
                    type="button"
                    className="link-button link-button-danger"
                    onClick={() => {
                      setDeleteError(null)
                      setDeleting(address)
                    }}
                    disabled={busyId !== null}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}

      {editing && (
        <AddressFormDialog
          address={editing === 'new' ? null : editing}
          defaultName={user ? `${user.first_name} ${user.last_name}`.trim() : ''}
          isFirstAddress={data?.count === 0}
          onSaved={handleSaved}
          onClose={() => setEditing(null)}
        />
      )}

      {deleting && (
        <ConfirmDialog
          title="Delete this address?"
          message={
            <>
              <p>
                The address for <strong>{deleting.full_name}</strong> in {deleting.city} will be deleted. This can't be
                undone.
              </p>
              {deleting.is_default && (
                <p className="helper-text">
                  It's your default address, so your newest remaining address becomes the default.
                </p>
              )}
            </>
          }
          confirmLabel="Delete address"
          confirmVariant="danger"
          submitting={busyId === deleting.id}
          error={deleteError}
          onConfirm={handleDelete}
          onCancel={() => {
            if (busyId === null) {
              setDeleting(null)
            }
          }}
        />
      )}
    </div>
  )
}
