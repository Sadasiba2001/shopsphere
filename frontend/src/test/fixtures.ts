import type {
  Address,
  AdminCategoryDetail,
  AdminPayment,
  AdminRefund,
  AdminReview,
  CategoryNode,
  Coupon,
  ManagedProduct,
  ManagedProductOption,
  Order,
  OrderItem,
  Payment,
  ProductImage,
  ReturnRequest,
  SellerOrder,
  Shop,
} from '../types'

const CREATED_AT = '2026-01-01T00:00:00Z'

export function approvedShop(overrides: Partial<Shop> = {}): Shop {
  return {
    id: 3,
    name: 'Asha Textiles',
    slug: 'asha-textiles',
    description: 'Handwoven sarees',
    business_email: 'shop@example.com',
    business_phone: '9876543210',
    gst_number: '27AAPFU0939F1ZV',
    address: '12 MG Road',
    city: 'Pune',
    state: 'Maharashtra',
    postal_code: '411001',
    country: 'India',
    approval_status: 'APPROVED',
    can_sell: true,
    rejection_reason: '',
    suspension_reason: '',
    suspended_at: null,
    submitted_at: CREATED_AT,
    reviewed_at: CREATED_AT,
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function categoryNode(
  overrides: Partial<CategoryNode> & { name: string },
  parent: CategoryNode | null = null,
): CategoryNode {
  const id = overrides.id ?? 1
  const slug = overrides.slug ?? overrides.name.toLowerCase()
  return {
    id,
    slug,
    description: '',
    parent: parent?.id ?? null,
    level: (parent?.level ?? 0) + 1,
    path: [...(parent?.path ?? []), { id, name: overrides.name, slug }],
    is_leaf: true,
    ...overrides,
  }
}

export function adminCategory(
  overrides: Partial<AdminCategoryDetail> & { name: string },
  parent: CategoryNode | null = null,
): AdminCategoryDetail {
  return {
    is_active: true,
    is_visible: true,
    child_count: 0,
    product_count: 0,
    available_product_count: 0,
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    deletion_blockers: [],
    ...categoryNode(overrides, parent),
    ...overrides,
  }
}

export function productImage(overrides: Partial<ProductImage> = {}): ProductImage {
  const id = overrides.id ?? 1
  return {
    id,
    image: `http://localhost/media/${id}.webp`,
    thumbnail: `http://localhost/media/${id}_thumb.webp`,
    width: 1200,
    height: 800,
    alt_text: '',
    color: '',
    is_primary: false,
    created_at: CREATED_AT,
    ...overrides,
  }
}

export function productOption(overrides: Partial<ManagedProductOption> = {}): ManagedProductOption {
  const option = { size: 'M', color: '', ...overrides }
  return {
    id: 1,
    label: [option.color, option.size].filter(Boolean).join(', '),
    swatch: null,
    in_stock: true,
    is_active: true,
    available_quantity: 10,
    ...option,
  }
}

export function managedProduct(overrides: Partial<ManagedProduct> = {}): ManagedProduct {
  return {
    id: 11,
    name: 'Cotton Saree',
    slug: 'cotton-saree',
    short_description: 'Handwoven cotton saree',
    description: 'Soft cotton saree from Pune.',
    sku: 'CS-001',
    price: '1500.00',
    discount_price: '1200.00',
    effective_price: '1200.00',
    in_stock: true,
    has_options: false,
    variants: [],
    average_rating: null,
    review_count: 0,
    brand: 'Asha',
    main_image: null,
    main_thumbnail: null,
    images: [],
    category: categoryNode({ id: 1, name: 'Sarees' }),
    shop: { id: 3, name: 'Asha Textiles', slug: 'asha-textiles' },
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    is_active: true,
    archived_at: null,
    available_quantity: 10,
    ...overrides,
  }
}

export function orderItem(overrides: Partial<OrderItem> = {}): OrderItem {
  return {
    id: 1,
    product_id: 11,
    shop: { id: 3, name: 'Asha Textiles' },
    product_name: 'Cotton Saree',
    product_sku: 'CS-001',
    size: '',
    color: '',
    product_image: null,
    unit_price: '1500.00',
    quantity: 2,
    discount_amount: '600.00',
    item_total: '2400.00',
    coupon_discount: '0.00',
    status: 'PENDING',
    can_cancel: true,
    ...overrides,
  }
}

export function customerOrder(overrides: Partial<Order> = {}): Order {
  return {
    id: 21,
    order_number: 'ORD-20260101-ABC',
    status: 'PENDING',
    payment_status: 'UNPAID',
    is_payable: true,
    item_count: 2,
    subtotal: '3000.00',
    discount_amount: '600.00',
    coupon_code: '',
    coupon_discount: '0.00',
    delivery_charge: '0.00',
    total_amount: '2400.00',
    delivery_address: {
      full_name: 'Test Buyer',
      phone: '9876543210',
      address_line1: '12 MG Road',
      address_line2: '',
      city: 'Pune',
      state: 'Maharashtra',
      postal_code: '411001',
      country: 'India',
      address_type: 'HOME',
    },
    customer_notes: '',
    shops: [{ id: 3, name: 'Asha Textiles', items: [orderItem()] }],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function sellerOrder(overrides: Partial<SellerOrder> = {}): SellerOrder {
  const order = customerOrder()
  return {
    id: order.id,
    order_number: order.order_number,
    status: 'PENDING',
    payment_status: 'PAID',
    items: [orderItem()],
    items_total: '2400.00',
    delivery_address: order.delivery_address,
    customer_notes: '',
    item_history: [],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function orderPayment(overrides: Partial<Payment> = {}): Payment {
  return {
    id: 31,
    reference: 'PAY-20260101-ABC',
    order_id: 21,
    order_number: 'ORD-20260101-ABC',
    gateway: 'RAZORPAY',
    razorpay_order_id: 'order_test001',
    razorpay_payment_id: null,
    amount: '2400.00',
    currency: 'INR',
    method: '',
    status: 'PENDING',
    failure_reason: '',
    paid_at: null,
    refunds: [],
    transactions: [],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function adminRefund(overrides: Partial<AdminRefund> = {}): AdminRefund {
  return {
    id: 41,
    reference: 'RFD-20260101-ABC',
    amount: '100.00',
    status: 'PROCESSED',
    reason: 'Damaged box',
    razorpay_refund_id: 'rfnd_test001',
    payment_id: 31,
    trigger: 'ADMIN',
    failure_reason: '',
    requested_by: null,
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function adminPayment(overrides: Partial<AdminPayment> = {}): AdminPayment {
  return {
    ...orderPayment({ status: 'SUCCESS', razorpay_payment_id: 'pay_test001', method: 'upi' }),
    refundable_amount: '2400.00',
    customer: { id: 5, email: 'buyer@example.com', first_name: 'Test' },
    refunds: [],
    transactions: [],
    ...overrides,
  }
}

export function deliveryAddress(overrides: Partial<Address> = {}): Address {
  return {
    id: 51,
    ...customerOrder().delivery_address,
    is_default: true,
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function adminReview(overrides: Partial<AdminReview> = {}): AdminReview {
  return {
    id: 61,
    author: 'Test B.',
    rating: 4,
    title: 'Lovely saree',
    comment: 'Soft cotton and true colours.',
    is_active: true,
    product: { id: 11, name: 'Cotton Saree', slug: 'cotton-saree' },
    customer: { id: 5, email: 'buyer@example.com' },
    shop: { id: 3, name: 'Asha Textiles' },
    moderations: [],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function coupon(overrides: Partial<Coupon> = {}): Coupon {
  return {
    id: 81,
    code: 'SAVE10',
    description: 'Ten percent off',
    discount_type: 'PERCENTAGE',
    discount_value: '10.00',
    maximum_discount: '200.00',
    minimum_order_amount: '0.00',
    starts_at: CREATED_AT,
    ends_at: null,
    usage_limit: null,
    usage_limit_per_customer: 1,
    times_used: 3,
    is_active: true,
    state: 'ACTIVE',
    products: [],
    categories: [],
    shops: [],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}

export function returnRequest(overrides: Partial<ReturnRequest> = {}): ReturnRequest {
  return {
    id: 91,
    reference: 'RET-20260101-ABC',
    status: 'REQUESTED',
    reason: 'DAMAGED',
    details: 'The border is torn.',
    refund_amount: '2400.00',
    refund: null,
    order: { id: 21, order_number: 'ORD-20260101-ABC' },
    item: orderItem({ status: 'DELIVERED', can_cancel: false }),
    actions: [],
    history: [
      {
        id: 1,
        previous_status: '',
        new_status: 'REQUESTED',
        note: '',
        changed_by_role: 'CUSTOMER',
        created_at: CREATED_AT,
      },
    ],
    created_at: CREATED_AT,
    updated_at: CREATED_AT,
    ...overrides,
  }
}
