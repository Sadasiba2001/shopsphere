import { Link, useNavigate } from 'react-router-dom'

import { PageHeader } from '../../../components/common/PageHeader'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { ProductForm, type ImageOutcome } from './ProductForm'

function createdState(message: string, image: ImageOutcome | undefined) {
  if (!image) {
    return { notice: `${message} Add some images so customers can see it.` }
  }
  if (image.error) {
    return { notice: `${message} The image wasn't uploaded: ${image.error} Add it again below.`, noticeTone: 'error' }
  }
  return { notice: `${message} The main image was uploaded.` }
}

export function SellerProductCreatePage() {
  const navigate = useNavigate()

  return (
    <ShopRequired>
      {(shop) => (
        <div className="stack">
          <PageHeader
            breadcrumbs={
              <>
                <Link to="/seller/products">Products</Link>
                <span aria-hidden="true">/</span>
                <span aria-current="page">Add product</span>
              </>
            }
            title="Add product"
          />
          {shop.can_sell ? (
            <section className="card">
              <ProductForm
                product={null}
                onSaved={(result, image) =>
                  navigate(`/seller/products/${result.product.id}`, { state: createdState(result.message, image) })
                }
                onCancel={() => navigate('/seller/products')}
              />
            </section>
          ) : (
            <SellingLockedNotice shop={shop} />
          )}
        </div>
      )}
    </ShopRequired>
  )
}
