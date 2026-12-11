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

function cellClassName<T>(column: TableColumn<T>) {
  const classes = []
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

  return (
    <div className="table-container">
      <table className="table">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} scope="col" className={cellClassName(column)}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map((column) => (
                <td key={column.key} className={cellClassName(column)}>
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
