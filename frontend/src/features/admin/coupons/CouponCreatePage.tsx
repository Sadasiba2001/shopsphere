import { Link, useNavigate } from 'react-router-dom'

import { PageHeader } from '../../../components/common/PageHeader'
import { CouponForm } from './CouponForm'

export function CouponCreatePage() {
  const navigate = useNavigate()
  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/coupons">Coupons</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">New coupon</span>
          </>
        }
        title="New coupon"
      />
      <CouponForm
        coupon={null}
        onSaved={({ coupon, message }) =>
          navigate(`/admin/coupons/${coupon.id}`, { replace: true, state: { savedMessage: message } })
        }
      />
    </div>
  )
}
