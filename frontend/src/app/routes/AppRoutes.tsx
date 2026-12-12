import { Navigate, Outlet, Route, Routes } from 'react-router-dom'

import { NotFound } from '../../components/common/NotFound'
import { CategoryDetailPage } from '../../features/admin/categories/CategoryDetailPage'
import { CategoryListPage } from '../../features/admin/categories/CategoryListPage'
import { CouponCreatePage } from '../../features/admin/coupons/CouponCreatePage'
import { CouponDetailPage } from '../../features/admin/coupons/CouponDetailPage'
import { CouponListPage } from '../../features/admin/coupons/CouponListPage'
import { AdminDashboardPage } from '../../features/admin/dashboard/AdminDashboardPage'
import { DeliveryPricingPage } from '../../features/admin/delivery/DeliveryPricingPage'
import { InventoryDetailPage } from '../../features/admin/inventory/InventoryDetailPage'
import { InventoryListPage } from '../../features/admin/inventory/InventoryListPage'
import { MovementListPage } from '../../features/admin/inventory/MovementListPage'
import { AdminOrderDetailPage } from '../../features/admin/orders/AdminOrderDetailPage'
import { AdminOrderListPage } from '../../features/admin/orders/AdminOrderListPage'
import { PaymentDetailPage } from '../../features/admin/payments/PaymentDetailPage'
import { PaymentListPage } from '../../features/admin/payments/PaymentListPage'
import { ProductDetailPage } from '../../features/admin/products/ProductDetailPage'
import { ProductListPage } from '../../features/admin/products/ProductListPage'
import { ReviewDetailPage } from '../../features/admin/reviews/ReviewDetailPage'
import { ReviewListPage } from '../../features/admin/reviews/ReviewListPage'
import { ProfilePage } from '../../features/account/ProfilePage'
import { ShopDetailPage } from '../../features/admin/shops/ShopDetailPage'
import { ShopListPage } from '../../features/admin/shops/ShopListPage'
import { UserDetailPage } from '../../features/admin/users/UserDetailPage'
import { UserListPage } from '../../features/admin/users/UserListPage'
import { ForgotPasswordPage } from '../../features/auth/pages/ForgotPasswordPage'
import { LoginPage } from '../../features/auth/pages/LoginPage'
import { RegisterPage } from '../../features/auth/pages/RegisterPage'
import { ResetPasswordPage } from '../../features/auth/pages/ResetPasswordPage'
import { AccountLayout } from '../../features/customer/account/AccountLayout'
import { AddressesPage } from '../../features/customer/account/AddressesPage'
import { OrderDetailPage } from '../../features/customer/account/OrderDetailPage'
import { OrdersPage } from '../../features/customer/account/OrdersPage'
import { ReviewsPage } from '../../features/customer/account/ReviewsPage'
import { WishlistPage } from '../../features/customer/account/WishlistPage'
import { ShoppingAssistantPage } from '../../features/customer/assistant/ShoppingAssistantPage'
import { CartPage } from '../../features/customer/cart/CartPage'
import { CatalogPage, CategoryProductsPage, ShopProductsPage } from '../../features/customer/catalog/CatalogPage'
import { ProductDetailPage as StoreProductDetailPage } from '../../features/customer/catalog/ProductDetailPage'
import { CheckoutPage } from '../../features/customer/checkout/CheckoutPage'
import { PaymentPage } from '../../features/customer/payments/PaymentPage'
import { HomePage } from '../../features/customer/home/HomePage'
import { ReturnDetailPage } from '../../features/returns/ReturnDetailPage'
import { ReturnListPage } from '../../features/returns/ReturnListPage'
import { SellerDashboardPage } from '../../features/seller/dashboard/SellerDashboardPage'
import { SellerInventoryDetailPage } from '../../features/seller/inventory/SellerInventoryDetailPage'
import { SellerInventoryListPage } from '../../features/seller/inventory/SellerInventoryListPage'
import { SellerOrderDetailPage } from '../../features/seller/orders/SellerOrderDetailPage'
import { SellerOrderListPage } from '../../features/seller/orders/SellerOrderListPage'
import { SellerProductCreatePage } from '../../features/seller/products/SellerProductCreatePage'
import { SellerProductDetailPage } from '../../features/seller/products/SellerProductDetailPage'
import { SellerProductListPage } from '../../features/seller/products/SellerProductListPage'
import { SellerReviewListPage } from '../../features/seller/reviews/SellerReviewListPage'
import { SellerShopListPage } from '../../features/seller/shop/SellerShopListPage'
import { ShopPage } from '../../features/seller/shop/ShopPage'
import { AdminLayout } from '../../layouts/AdminLayout'
import { AuthLayout } from '../../layouts/AuthLayout'
import { CustomerLayout } from '../../layouts/CustomerLayout'
import { SellerLayout } from '../../layouts/SellerLayout'
import { GuestOnly } from './GuestOnly'
import { RequireRole } from './RequireRole'

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<CustomerLayout />}>
        <Route index element={<HomePage />} />
        <Route path="products" element={<CatalogPage />} />
        <Route path="products/:slug" element={<StoreProductDetailPage />} />
        <Route path="categories/:slug" element={<CategoryProductsPage />} />
        <Route path="shops/:slug" element={<ShopProductsPage />} />
        <Route path="assistant" element={<ShoppingAssistantPage />} />
        <Route
          element={
            <RequireRole roles={['CUSTOMER']}>
              <Outlet />
            </RequireRole>
          }
        >
          <Route path="cart" element={<CartPage />} />
          <Route path="checkout" element={<CheckoutPage />} />
          <Route path="my-orders/:orderId/payment" element={<PaymentPage />} />
          <Route element={<AccountLayout />}>
            <Route path="my-profile" element={<ProfilePage />} />
            <Route path="my-addresses" element={<AddressesPage />} />
            <Route path="my-wishlist" element={<WishlistPage />} />
            <Route path="my-reviews" element={<ReviewsPage />} />
            <Route path="my-returns" element={<ReturnListPage scope="customer" />} />
            <Route path="my-returns/:returnId" element={<ReturnDetailPage scope="customer" />} />
            <Route path="my-orders" element={<OrdersPage />} />
            <Route path="my-orders/:orderId" element={<OrderDetailPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFound />} />
      </Route>
      <Route element={<AuthLayout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/register"
          element={
            <GuestOnly>
              <RegisterPage key="customer" accountType="customer" />
            </GuestOnly>
          }
        />
        <Route
          path="/register/seller"
          element={
            <GuestOnly>
              <RegisterPage key="seller" accountType="seller" />
            </GuestOnly>
          }
        />
        <Route
          path="/forgot-password"
          element={
            <GuestOnly>
              <ForgotPasswordPage />
            </GuestOnly>
          }
        />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
      </Route>
      <Route
        path="/seller"
        element={
          <RequireRole roles={['SELLER']}>
            <SellerLayout />
          </RequireRole>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<SellerDashboardPage />} />
        <Route path="shop" element={<SellerShopListPage />} />
        <Route path="shop/:shopId" element={<ShopPage />} />
        <Route path="products" element={<SellerProductListPage />} />
        <Route path="products/new" element={<SellerProductCreatePage />} />
        <Route path="products/:productId" element={<SellerProductDetailPage />} />
        <Route path="inventory" element={<SellerInventoryListPage key="all" mode="all" />} />
        <Route path="inventory/low-stock" element={<SellerInventoryListPage key="low" mode="low" />} />
        <Route path="inventory/:productId" element={<SellerInventoryDetailPage />} />
        <Route path="inventory/:productId/options/:variantId" element={<SellerInventoryDetailPage />} />
        <Route path="reviews" element={<SellerReviewListPage />} />
        <Route path="returns" element={<ReturnListPage scope="seller" />} />
        <Route path="returns/:returnId" element={<ReturnDetailPage scope="seller" />} />
        <Route path="orders" element={<SellerOrderListPage />} />
        <Route path="orders/:orderId" element={<SellerOrderDetailPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="*" element={<NotFound backTo="/seller/dashboard" backLabel="Back to dashboard" />} />
      </Route>
      <Route
        path="/admin"
        element={
          <RequireRole roles={['ADMIN']}>
            <AdminLayout />
          </RequireRole>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<AdminDashboardPage />} />
        <Route path="users" element={<UserListPage />} />
        <Route path="users/:userId" element={<UserDetailPage />} />
        <Route path="shops" element={<ShopListPage key="all" mode="all" />} />
        <Route path="shops/pending" element={<ShopListPage key="pending" mode="pending" />} />
        <Route path="shops/:shopId" element={<ShopDetailPage />} />
        <Route path="products" element={<ProductListPage />} />
        <Route path="products/:productId" element={<ProductDetailPage />} />
        <Route path="categories" element={<CategoryListPage />} />
        <Route path="categories/:categoryId" element={<CategoryDetailPage />} />
        <Route path="inventory" element={<InventoryListPage key="all" mode="all" />} />
        <Route path="inventory/low-stock" element={<InventoryListPage key="low" mode="low" />} />
        <Route path="inventory/movements" element={<MovementListPage />} />
        <Route path="inventory/:productId" element={<InventoryDetailPage />} />
        <Route path="inventory/:productId/options/:variantId" element={<InventoryDetailPage />} />
        <Route path="returns" element={<ReturnListPage scope="admin" />} />
        <Route path="returns/:returnId" element={<ReturnDetailPage scope="admin" />} />
        <Route path="orders" element={<AdminOrderListPage />} />
        <Route path="orders/:orderId" element={<AdminOrderDetailPage />} />
        <Route path="reviews" element={<ReviewListPage />} />
        <Route path="reviews/:reviewId" element={<ReviewDetailPage />} />
        <Route path="coupons" element={<CouponListPage />} />
        <Route path="coupons/new" element={<CouponCreatePage />} />
        <Route path="coupons/:couponId" element={<CouponDetailPage />} />
        <Route path="delivery" element={<DeliveryPricingPage />} />
        <Route path="payments" element={<PaymentListPage />} />
        <Route path="payments/:paymentId" element={<PaymentDetailPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="*" element={<NotFound backTo="/admin/dashboard" backLabel="Back to dashboard" />} />
      </Route>
    </Routes>
  )
}
