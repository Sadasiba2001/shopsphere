import { Link } from 'react-router-dom'

interface NotFoundProps {
  title?: string
  message?: string
  backTo?: string
  backLabel?: string
}

export function NotFound({
  title = 'Page not found',
  message = "The page you're looking for doesn't exist or has moved.",
  backTo = '/',
  backLabel = 'Go to home',
}: NotFoundProps) {
  return (
    <div className="card empty-state">
      <h1 className="section-title">{title}</h1>
      <p>{message}</p>
      <Link to={backTo} className="btn btn-primary">
        {backLabel}
      </Link>
    </div>
  )
}
