interface PageLoaderProps {
  label?: string
  fullPage?: boolean
}

export function PageLoader({ label = 'Loading…', fullPage = false }: PageLoaderProps) {
  return (
    <div className={fullPage ? 'full-page' : 'page-loader'} role="status">
      <span className="spinner" aria-hidden="true" />
      <span className="sr-only">{label}</span>
    </div>
  )
}
