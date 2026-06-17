// ─── Enums ────────────────────────────────────────────────────────────────────
export type UserRole = 'buyer' | 'seller' | 'moderator' | 'superadmin'
export type ProductStatus = 'pending' | 'active' | 'rejected' | 'blocked'
export type OrderStatus =
  | 'pending_payment'
  | 'paid'
  | 'processing'
  | 'shipped'
  | 'delivered'
  | 'completed'
  | 'cancelled'
  | 'refunded'
export type PaymentStatus = 'pending' | 'succeeded' | 'cancelled' | 'refunded'
export type ReferralType = 'buyer' | 'seller'
export type ReportStatus = 'open' | 'in_review' | 'resolved' | 'dismissed'
export type DiscountType = 'percent' | 'fixed'

// ─── Entities ─────────────────────────────────────────────────────────────────
export interface User {
  id: number
  email: string
  full_name: string
  phone?: string
  role: UserRole
  referral_code?: string
  balance: string
  bonus_balance: string
  is_active: boolean
  is_staff: boolean
  is_superuser: boolean
  created_at: string
}

export interface Shop {
  id: number
  owner_id: number
  name: string
  description?: string
  logo_url?: string
  commission_percent?: string
  is_active: boolean
  rating: string
  total_sales: number
  created_at: string
}

export interface Category {
  id: number
  parent_id?: number
  name: string
  slug: string
  image?: string
  sort_order: number
  children: Category[]
}

export interface ProductImage {
  id: number
  url: string
  is_main: boolean
  sort_order: number
}

export interface Product {
  id: number
  shop_id: number
  category_id: number
  title: string
  description?: string
  price: string
  compare_at_price?: string
  quantity: number
  weight_g: number
  status: ProductStatus
  moderation_reason?: string
  rating: string
  reviews_count: number
  views_count: number
  images: ProductImage[]
  created_at: string
}

export interface CartItem {
  id: number
  product_id: number
  quantity: number
  product: Product
}

export interface OrderItem {
  id: number
  product_id: number
  quantity: number
  price_at_time: string
  product: Product
}

export interface DeliveryInfo {
  id: number
  delivery_service: string
  tracking_number?: string
  cost: string
  estimated_days: number
  city_from: string
  city_to: string
  address: string
  shipped_at?: string
  delivered_at?: string
}

export interface Payment {
  id: number
  order_id: number
  gateway: string
  gateway_payment_id?: string
  amount: string
  status: PaymentStatus
  confirmation_url?: string
  paid_at?: string
}

export interface Order {
  id: number
  buyer_id: number
  total_price: string
  subtotal: string
  delivery_cost: string
  platform_fee: string
  seller_net: string
  commission_percent_used: string
  bonus_used: string
  coupon_discount: string
  status: OrderStatus
  delivery_address: string
  items: OrderItem[]
  payment?: Payment
  delivery_info?: DeliveryInfo
  created_at: string
  updated_at: string
}

export interface Review {
  id: number
  user_id: number
  product_id: number
  rating: number
  text?: string
  created_at: string
  user: User
}

export interface Coupon {
  id: number
  code: string
  discount_type: DiscountType
  discount_value: string
  valid_from: string
  valid_until: string
  max_uses: number
  used_count: number
  min_order_amount: string
  is_active: boolean
}

export interface Report {
  id: number
  reporter_id: number
  target_type: string
  target_id: number
  reason: string
  status: ReportStatus
  moderator_id?: number
  resolution?: string
  created_at: string
}

export interface Referral {
  id: number
  referrer_id: number
  referred_user_id: number
  type: ReferralType
  code: string
  reward_paid: boolean
  created_at: string
}

export interface Setting {
  key: string
  value: string
  description?: string
  updated_at: string
}

export interface DashboardStats {
  total_orders: number
  orders_today: number
  total_revenue: string
  revenue_today: string
  total_users: number
  new_users_today: number
  total_products: number
  pending_moderation: number
  open_reports: number
}

// ─── API Response wrappers ────────────────────────────────────────────────────
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface DeliveryCalculation {
  cost: string
  estimated_days: number
  service: string
}

export interface ReferralStats {
  referral_code: string
  referral_link: string
  total_referred: number
  paid_rewards: number
  bonus_balance: string
  balance: string
}

export interface Token {
  access_token: string
  refresh_token: string
  token_type: string
}
