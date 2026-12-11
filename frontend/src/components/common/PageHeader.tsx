import type { ReactNode } from 'react'

interface PageHeaderProps {
  title: ReactNode
  description?: ReactNode
  badge?: ReactNode
  actions?: ReactNode
  breadcrumbs?: ReactNode
}

export function PageHeader({ title, description, badge, actions, breadcrumbs }: PageHeaderProps) {
  return (
    <div className="page-intro">
      {breadcrumbs && (
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          {breadcrumbs}
        </nav>
      )}
      <div className="page-header">
        <div>
          <div className="page-header-title">
            <h1 className="page-title">{title}</h1>
            {badge}
          </div>
          {description && <p className="page-description">{description}</p>}
        </div>
        {actions && <div className="page-actions">{actions}</div>}
      </div>
    </div>
  )
}
