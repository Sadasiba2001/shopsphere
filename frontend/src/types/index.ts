export type Role = 'CUSTOMER' | 'SELLER' | 'ADMIN'

export type FieldErrors = Record<string, string[]>

export interface ApiSuccess<T> {
  success: true
  message: string
  data: T
}

export interface ApiErrorBody {
  success: false
  message: string
  errors?: Record<string, unknown>
}

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface User {
  id: number
  email: string
  first_name: string
  last_name: string
  phone: string
  role: Role
  date_joined: string
}

export interface UserSummary {
  id: number
  email: string
  first_name: string
  last_name: string
}

export type AccountStatus = 'ACTIVE' | 'SUSPENDED' | 'DEACTIVATED' | 'DELETED'

export interface AdminUser extends User {
  account_status: AccountStatus
  status_reason: string
  suspended_at: string | null
  deleted_at: string | null
  last_login: string | null
  is_protected: boolean
  shop: { id: number; name: string; approval_status: ShopStatus } | null
}

export interface UserAdminAction {
  id: number
  action: 'SUSPEND' | 'DEACTIVATE' | 'REACTIVATE'
  reason: string
  performed_by: { id: number; email: string } | null
  created_at: string
}

export interface AuthTokens {
  access: string
  refresh: string
}

export interface LoginResult {
  user: User
  tokens: AuthTokens
}

export interface GoogleLoginResult extends LoginResult {
  created: boolean
}

export interface GoogleConnection {
  connected: boolean
}

export interface ProfileChanges {
  first_name?: string
  last_name?: string
  phone?: string
}

export interface PasswordChange {
  current_password: string
  new_password: string
}

export interface AccountDeletionBlocker {
  code: string
  message: string
  count: number
}

export interface AccountDeletionEligibility {
  can_delete: boolean
  blockers: AccountDeletionBlocker[]
}

export interface AccountDeletionInput {
  password: string
  confirmation: string
  reason: string
}

export type ShopStatus = 'DRAFT' | 'PENDING' | 'APPROVED' | 'REJECTED' | 'SUSPENDED' | 'CLOSED'

export interface Shop {
  id: number
  name: string
  slug: string
  description: string
  business_email: string
  business_phone: string
  gst_number: string
  address: string
  city: string
  state: string
  postal_code: string
  country: string
  approval_status: ShopStatus
  rejection_reason: string
  suspension_reason: string
  suspended_at: string | null
  can_sell: boolean
  submitted_at: string | null
  reviewed_at: string | null
  created_at: string
  updated_at: string
}

export interface AdminShop extends Shop {
  owner: UserSummary
  reviewed_by: UserSummary | null
}

export type BadgeTone = 'success' | 'error' | 'warning' | 'info' | 'neutral'

export interface ShopSummary {
  id: number
  name: string
  slug: string
}

export interface CategoryPathStep {
  id: number
  name: string
  slug: string
}

export interface Category extends CategoryPathStep {
  description: string
  parent: number | null
  level: number
  path: CategoryPathStep[]
}

export interface CategoryNode extends Category {
  is_leaf: boolean
}

export interface AdminCategory extends CategoryNode {
  is_active: boolean
  is_visible: boolean
  child_count: number
  product_count: number
  available_product_count: number
  created_at: string
  updated_at: string
}

export interface AdminCategoryDetail extends AdminCategory {
  deletion_blockers: string[]
}

export interface CategoryDeletion {
  deleted_category_ids: number[]
  unassigned_product_count: number
}

export interface CategoryInput {
  parent?: number | null
  name?: string
  description?: string
  is_active?: boolean
}

export interface ProductImage {
  id: number
  image: string
  thumbnail: string
  width: number | null
  height: number | null
  alt_text: string
  color: string
  is_primary: boolean
  created_at: string
}

export interface ProductOption {
  id: number
  size: string
  color: string
  label: string
  swatch: string | null
  in_stock: boolean
}

export interface ManagedProductOption extends ProductOption {
  is_active: boolean
  available_quantity: number
}

export interface OptionChoices {
  size_groups: { name: string; sizes: string[] }[]
  colors: { name: string; swatch: string | null }[]
}

export interface ProductOptionInput {
  size: string
  color: string
  initial_quantity: number
}

export interface CatalogProduct {
  id: number
  name: string
  slug: string
  short_description: string
  description: string
  sku: string
  price: string
  discount_price: string | null
  effective_price: string
  in_stock: boolean
  has_options: boolean
  variants: ProductOption[]
  average_rating: string | null
  review_count: number
  brand: string
  main_image: string | null
  main_thumbnail: string | null
  images: ProductImage[]
  category: Category | null
  shop: ShopSummary
  created_at: string
  updated_at: string
}

export type CatalogProductCard = Pick<
  CatalogProduct,
  | 'id'
  | 'name'
  | 'slug'
  | 'price'
  | 'discount_price'
  | 'effective_price'
  | 'in_stock'
  | 'average_rating'
  | 'review_count'
  | 'main_thumbnail'
  | 'category'
  | 'shop'
>

export interface CategoryShelf {
  category: CategoryNode
  products: CatalogProductCard[]
}

export interface HomeCatalog {
  categories: CategoryNode[]
  new_arrivals: CatalogProductCard[]
  category_shelves: CategoryShelf[]
}

export interface ManagedProduct extends CatalogProduct {
  variants: ManagedProductOption[]
  is_active: boolean
  archived_at: string | null
  available_quantity: number
}

export type AdminProduct = ManagedProduct

export type DateOrdering = 'newest' | 'oldest'
export type NameOrdering = DateOrdering | 'name' | '-name'
export type AmountOrdering = DateOrdering | 'amount' | '-amount'
export type RatingOrdering = DateOrdering | 'rating' | '-rating'
export type CodeOrdering = DateOrdering | 'code' | '-code'
export type ProductOrdering = NameOrdering | 'price' | '-price'
export type InventoryOrdering = NameOrdering | 'quantity' | '-quantity'

export interface InventoryProduct {
  id: number
  name: string
  slug: string
  sku: string
  is_active: boolean
}

export interface InventoryVariant {
  id: number
  size: string
  color: string
  label: string
  is_active: boolean
}

export interface Inventory {
  product: InventoryProduct
  variant: InventoryVariant
  available_quantity: number
  low_stock_threshold: number
  in_stock: boolean
  is_low_stock: boolean
  updated_at: string
}

export interface AdminInventory extends Inventory {
  shop: ShopSummary
}

export type MovementType = 'STOCK_IN' | 'STOCK_OUT' | 'ADJUSTMENT' | 'ORDER_DEDUCTION' | 'ORDER_RESTORATION'

export interface StockMovement {
  id: number
  product_id: number
  variant: InventoryVariant
  movement_type: MovementType
  quantity: number
  change: number
  previous_quantity: number
  new_quantity: number
  reason: string
  reference: string
  performed_by_role: Role | null
  created_at: string
}

export interface AdminStockMovement extends StockMovement {
  performed_by: UserSummary | null
  shop: ShopSummary
}

export interface StockAdjustment {
  new_quantity: number
  reason: string
}

export interface StockIn {
  quantity: number
  reason?: string
  reference?: string
}

export interface StockOut {
  quantity: number
  reason: string
  reference?: string
}

export interface ShopDetailsInput {
  name?: string
  description?: string
  business_email?: string
  business_phone?: string
  gst_number?: string
  address?: string
  city?: string
  state?: string
  postal_code?: string
  country?: string
}

export interface ProductInput {
  category?: number
  name?: string
  short_description?: string
  description?: string
  sku?: string
  price?: string
  discount_price?: string | null
  brand?: string
}

export interface ProductCreateInput extends ProductInput {
  category: number
  name: string
  sku: string
  price: string
  initial_quantity?: number
  options?: ProductOptionInput[]
}

export interface CustomerRegistration {
  email: string
  password: string
  first_name: string
  last_name?: string
  phone?: string
}

export interface SellerRegistration extends CustomerRegistration {
  phone: string
}

export interface PasswordReset {
  uid: string
  token: string
  new_password: string
}

export type CartProduct = Pick<
  CatalogProduct,
  'id' | 'name' | 'slug' | 'brand' | 'price' | 'discount_price' | 'in_stock' | 'has_options' | 'main_image' | 'main_thumbnail' | 'shop'
>

export type CartLineStatus = 'AVAILABLE' | 'UNAVAILABLE' | 'OPTION_UNAVAILABLE' | 'INSUFFICIENT_STOCK'

export interface CartLine {
  id: number
  product: CartProduct
  variant: InventoryVariant
  thumbnail: string | null
  quantity: number
  original_unit_price: string
  unit_price: string
  discount: string
  item_total: string
  status: CartLineStatus
  is_available: boolean
  problem: string | null
}

export interface CartTotals {
  item_count: number
  subtotal: string
  discount_total: string
  coupon_code?: string
  coupon_discount?: string
  delivery_charge: string
  total: string
}

export interface Cart extends CartTotals {
  items: CartLine[]
  has_issues: boolean
}

export type AddressType = 'HOME' | 'WORK' | 'OTHER'

export interface Address {
  id: number
  full_name: string
  phone: string
  address_line1: string
  address_line2: string
  city: string
  state: string
  postal_code: string
  country: string
  address_type: AddressType
  is_default: boolean
  created_at: string
  updated_at: string
}

export interface AddressInput {
  full_name?: string
  phone?: string
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  postal_code?: string
  country?: string
  address_type?: AddressType
}

export interface AddressCreateInput extends AddressInput {
  full_name: string
  phone: string
  address_line1: string
  city: string
  state: string
  postal_code: string
  is_default?: boolean
}

export interface CheckoutPreview extends CartTotals {
  address: Address
  items: CartLine[]
}

export type OrderStatus = 'PENDING' | 'CONFIRMED' | 'PROCESSING' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED'

export interface DeliveryAddress {
  full_name: string
  phone: string
  address_line1: string
  address_line2: string
  city: string
  state: string
  postal_code: string
  country: string
  address_type: AddressType
}

export interface OrderItem {
  id: number
  product_id: number
  shop: { id: number; name: string }
  product_name: string
  product_sku: string
  size: string
  color: string
  product_image: string | null
  unit_price: string
  quantity: number
  discount_amount: string
  item_total: string
  coupon_discount: string
  status: OrderStatus
  can_cancel: boolean
}

export interface OrderShopGroup {
  id: number
  name: string
  items: OrderItem[]
}

export interface OrderHistoryEntry {
  id: number
  order_item_id: number | null
  product_name: string | null
  previous_status: OrderStatus | ''
  new_status: OrderStatus
  reason: string
  changed_by_role: Role | null
  created_at: string
}

export interface AdminOrderHistoryEntry extends OrderHistoryEntry {
  changed_by: { id: number; email: string; role: Role } | null
}

export type OrderPaymentStatus = 'UNPAID' | 'PAID' | 'PARTIALLY_REFUNDED' | 'REFUNDED'

export interface Order {
  id: number
  order_number: string
  status: OrderStatus
  payment_status: OrderPaymentStatus
  is_payable: boolean
  item_count: number
  subtotal: string
  discount_amount: string
  coupon_code: string
  coupon_discount: string
  delivery_charge: string
  total_amount: string
  delivery_address: DeliveryAddress
  customer_notes: string
  shops: OrderShopGroup[]
  created_at: string
  updated_at: string
}

export interface OrderTracking {
  id: number
  order_number: string
  status: OrderStatus
  items: OrderItem[]
  history: OrderHistoryEntry[]
  created_at: string
  updated_at: string
}

export interface SellerOrder {
  id: number
  order_number: string
  status: OrderStatus
  payment_status: OrderPaymentStatus
  items: OrderItem[]
  items_total: string
  delivery_address: DeliveryAddress
  customer_notes: string
  item_history: OrderHistoryEntry[]
  created_at: string
  updated_at: string
}

export interface AdminOrder extends Order {
  customer: { id: number; email: string; first_name: string; last_name: string }
  history: AdminOrderHistoryEntry[]
}

export type PaymentStatus =
  | 'PENDING'
  | 'PROCESSING'
  | 'SUCCESS'
  | 'FAILED'
  | 'REFUND_PENDING'
  | 'PARTIALLY_REFUNDED'
  | 'REFUNDED'

export type RefundStatus = 'PENDING' | 'PROCESSED' | 'FAILED'

export interface PaymentCheckout {
  payment_id: number
  payment_reference: string
  order_id: number
  razorpay_order_id: string
  razorpay_key_id: string
  amount: number
  currency: string
  status: PaymentStatus
}

export interface PaymentConfirmation {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

export interface Refund {
  id: number
  reference: string
  amount: string
  status: RefundStatus
  reason: string
  razorpay_refund_id: string | null
  created_at: string
  updated_at: string
}

export interface AdminRefund extends Refund {
  payment_id: number
  trigger: 'ADMIN' | 'CANCELLATION' | 'RETURN'
  failure_reason: string
  requested_by: { id: number; email: string } | null
}

export interface PaymentTransaction {
  id: number
  transaction_type: string
  status: 'PENDING' | 'SUCCESS' | 'FAILED'
  amount: string
  refund_id: number | null
  created_at: string
}

export interface AdminPaymentTransaction extends PaymentTransaction {
  source: string
  gateway_reference: string
}

export interface Payment {
  id: number
  reference: string
  order_id: number
  order_number: string
  gateway: string
  razorpay_order_id: string
  razorpay_payment_id: string | null
  amount: string
  currency: string
  method: string
  status: PaymentStatus
  failure_reason: string
  paid_at: string | null
  refunds: Refund[]
  transactions: PaymentTransaction[]
  created_at: string
  updated_at: string
}

export interface AdminPayment extends Payment {
  refundable_amount: string
  customer: { id: number; email: string; first_name: string }
  refunds: AdminRefund[]
  transactions: AdminPaymentTransaction[]
}

export interface DeliveryPricing {
  id: number
  charge: string
  free_delivery_minimum: string | null
  created_by: { id: number; email: string } | null
  created_at: string
}

export interface Review {
  id: number
  author: string
  rating: number
  title: string
  comment: string
  created_at: string
  updated_at: string
}

export interface ReviewedProduct {
  id: number
  name: string
  slug: string
}

export interface SellerReview extends Review {
  product: ReviewedProduct
}

export interface CustomerReview extends SellerReview {
  is_active: boolean
}

export interface ReviewModeration {
  id: number
  is_active: boolean
  reason: string
  moderated_by: { id: number; email: string } | null
  created_at: string
}

export interface AdminReview extends CustomerReview {
  customer: { id: number; email: string }
  shop: { id: number; name: string }
  moderations: ReviewModeration[]
}

export interface ReviewStatus {
  can_review: boolean
  review: CustomerReview | null
}

export interface ReviewInput {
  rating: number
  title: string
  comment: string
}

export type WishlistProduct = CartLine['product']

export interface WishlistItem {
  id: number
  product: WishlistProduct
  is_available: boolean
  created_at: string
}

export type CouponDiscountType = 'FIXED' | 'PERCENTAGE'

export type CouponState = 'ACTIVE' | 'INACTIVE' | 'SCHEDULED' | 'EXPIRED' | 'USED_UP'

export interface NamedRecord {
  id: number
  name: string
}

export interface Coupon {
  id: number
  code: string
  description: string
  discount_type: CouponDiscountType
  discount_value: string
  maximum_discount: string | null
  minimum_order_amount: string
  starts_at: string
  ends_at: string | null
  usage_limit: number | null
  usage_limit_per_customer: number | null
  times_used: number
  is_active: boolean
  state: CouponState
  products: NamedRecord[]
  categories: NamedRecord[]
  shops: NamedRecord[]
  created_at: string
  updated_at: string
}

export interface CouponInput {
  code?: string
  description: string
  discount_type: CouponDiscountType
  discount_value: string
  maximum_discount: string | null
  minimum_order_amount: string
  starts_at?: string
  ends_at: string | null
  usage_limit: number | null
  usage_limit_per_customer: number | null
  products: number[]
  categories: number[]
  shops: number[]
}

export type ReturnStatus =
  | 'REQUESTED'
  | 'SELLER_ACCEPTED'
  | 'SELLER_REJECTED'
  | 'APPROVED'
  | 'REJECTED'
  | 'COMPLETED'
  | 'CANCELLED'

export type ReturnReason = 'DAMAGED' | 'WRONG_ITEM' | 'NOT_AS_DESCRIBED' | 'NO_LONGER_NEEDED' | 'OTHER'

export type ReturnAction = 'cancel' | 'accept' | 'approve' | 'reject' | 'complete' | 'refund'

export interface ReturnHistoryEntry {
  id: number
  previous_status: ReturnStatus | ''
  new_status: ReturnStatus
  note: string
  changed_by_role: Role | null
  changed_by?: { id: number; email: string; role: Role } | null
  created_at: string
}

export interface ReturnRequest {
  id: number
  reference: string
  status: ReturnStatus
  reason: ReturnReason
  details: string
  refund_amount: string
  refund: { status: RefundStatus; amount: string; payment_id?: number } | null
  order: { id: number; order_number: string }
  item: OrderItem
  actions: ReturnAction[]
  history: ReturnHistoryEntry[]
  is_restocked?: boolean
  customer?: { id: number; email: string; first_name: string; last_name: string }
  created_at: string
  updated_at: string
}

export interface ItemReturnState {
  order_item_id: number
  can_return: boolean
  blocked_reason: string | null
  return_request: Pick<ReturnRequest, 'id' | 'reference' | 'status'> | null
}

export interface AssistantSearch {
  keywords: string[]
  category_id: number | null
  category_name: string | null
  brand: string | null
  min_price: string | null
  max_price: string | null
  in_stock_only: boolean
  sort: string
}

export interface AssistantAnswer {
  reply: string
  recommended_product_ids: number[]
  search: AssistantSearch
  broadened: boolean
  products: CatalogProduct[]
}
