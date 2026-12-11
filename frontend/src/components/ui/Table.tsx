import type { ReactNode } from 'react'

export interface TableColumn<T> {
  key: string
  header: ReactNode
  render: (row: T) => ReactNode
  align?: 'left' | 'right'
  hideOn?: 'mobile' | 'tablet'
}

interface TableProps<T> {
  columns: TableColumn<T>[]
  rows: T[]
  rowKey: (row: T) => string | number
  caption: string
  emptyMessage?: ReactNode
}

function isTextHeader<T>(column: TableColumn<T>) {
  return typeof column.header === 'string'
}

function cellClassName<T>(column: TableColumn<T>, primaryKey: string | undefined) {
  const classes = []
  if (column.key === primaryKey) {
    classes.push('is-primary')
  }
  if (column.key === 'actions') {
    classes.push('is-actions')
  }
  if (!isTextHeader(column)) {
    classes.push('is-control')
  }
  if (column.align === 'right') {
    classes.push('text-right')
  }
  if (column.hideOn) {
    classes.push(`hide-${column.hideOn}`)
  }
  return classes.join(' ') || undefined
}

export function Table<T>({ columns, rows, rowKey, caption, emptyMessage = 'No records found.' }: TableProps<T>) {
  if (rows.length === 0) {
    return (
      <div className="table-container">
        <div className="empty-state">{emptyMessage}</div>
      </div>
    )
  }

  const primaryKey = columns.find(isTextHeader)?.key

  return (
    <div className="table-container">
      <table className="table" role="table">
        <caption className="sr-only">{caption}</caption>
        <thead role="rowgroup" className={columns.every(isTextHeader) ? undefined : 'has-controls'}>
          <tr role="row">
            {columns.map((column) => (
              <th key={column.key} scope="col" role="columnheader" className={cellClassName(column, primaryKey)}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup">
          {rows.map((row) => (
            <tr key={rowKey(row)} role="row">
              {columns.map((column) => (
                <td
                  key={column.key}
                  role="cell"
                  className={cellClassName(column, primaryKey)}
                  data-label={isTextHeader(column) ? column.header : undefined}
                >
                  {column.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
