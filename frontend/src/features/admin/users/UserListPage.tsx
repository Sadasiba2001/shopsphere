import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listUsers } from '../../../services/adminUserService'
import type { AdminUser } from '../../../types'
import { formatDate } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { parseOption, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { NAME_SORT_OPTIONS } from '../../common/sortOptions'
import { ACCOUNT_STATUS_LABELS, ACCOUNT_STATUSES, ROLE_LABELS, ROLES } from './accountStatus'
import { AccountStatusBadge } from './AccountStatusBadge'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'role', 'status']

const columns: TableColumn<AdminUser>[] = [
  {
    key: 'user',
    header: 'User',
    render: (user) => (
      <>
        <Link to={`/admin/users/${user.id}`} className="cell-primary">
          {formatName(user)}
        </Link>
        <div className="cell-secondary">{user.email}</div>
      </>
    ),
  },
  { key: 'role', header: 'Role', render: (user) => ROLE_LABELS[user.role] },
  { key: 'phone', header: 'Phone', hideOn: 'tablet', render: (user) => user.phone || '—' },
  { key: 'joined', header: 'Joined', hideOn: 'mobile', render: (user) => formatDate(user.date_joined) },
  { key: 'status', header: 'Status', render: (user) => <AccountStatusBadge status={user.account_status} /> },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    hideOn: 'mobile',
    render: (user) => (
      <Link to={`/admin/users/${user.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function UserListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), NAME_SORT_OPTIONS)
  const search = parseText(searchParams.get('search'))
  const role = parseOption(searchParams.get('role'), ROLES)
  const status = parseOption(searchParams.get('status'), ACCOUNT_STATUSES)

  const loadUsers = useCallback(
    () => listUsers({ search, role, status, ordering, page, pageSize: PAGE_SIZE }),
    [search, role, status, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadUsers)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        title="User management"
        actions={
          <>
            <FilterMenu label="Filter users" filterKeys={FILTER_KEYS}>
              <Input label="Search" name="search" defaultValue={search ?? ''} maxLength={100} placeholder="Name, email or phone" />
              <Select label="Role" name="role" defaultValue={role ?? ''}>
                <option value="">All roles</option>
                {ROLES.map((option) => (
                  <option key={option} value={option}>
                    {ROLE_LABELS[option]}
                  </option>
                ))}
              </Select>
              <Select label="Status" name="status" defaultValue={status ?? ''}>
                <option value="">All statuses</option>
                {ACCOUNT_STATUSES.map((option) => (
                  <option key={option} value={option}>
                    {ACCOUNT_STATUS_LABELS[option]}
                  </option>
                ))}
              </Select>
            </FilterMenu>
            <SortMenu label="Sort users" options={NAME_SORT_OPTIONS} />
          </>
        }
      />

      {loading && <PageLoader label="Loading users" />}

      {error && (
        <LoadError
          title="We couldn't load the users."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}

      {data && (
        <>
          <Table
            caption="Users"
            columns={columns}
            rows={data.results}
            rowKey={(user) => user.id}
            emptyMessage={hasFilters ? 'No users match these filters.' : 'No users have registered yet.'}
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
