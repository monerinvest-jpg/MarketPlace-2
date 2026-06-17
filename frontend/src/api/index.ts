import { api } from './client'
import type {
  Token, User, Shop, Category, Product, CartItem, Order,
  Review, Coupon, Report, Referral, Setting, DashboardStats,
  PaginatedResponse, DeliveryCalculation, ReferralStats,
} from '@/types'

// ─── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (data: {
    email: string; password: string; full_name: string;
    phone?: string; role?: string; referral_code?: string
  }) => api.post<User>('/auth/register', data).then(r => r.data),

  login: (email: string, password: string) =>
    api.post<Token>('/auth/login', { email, password }).then(r => r.data),

  refresh: (refresh_token: string) =>
    api.post<Token>('/auth/refresh', { refresh_token }).then(r => r.data),

  me: () => api.get<User>('/auth/me').then(r => r.data),
}

// ─── Users ────────────────────────────────────────────────────────────────────
export const usersApi = {
  updateProfile: (data: { full_name?: string; phone?: string; password?: string }) =>
    api.patch<User>('/users/me', data).then(r => r.data),

  getReferralStats: () => api.get<ReferralStats>('/users/me/referral-stats').then(r => r.data),

  getBalanceHistory: () => api.get('/users/me/balance-history').then(r => r.data),
}

// ─── Products ─────────────────────────────────────────────────────────────────
export const productsApi = {
  list: (params?: {
    page?: number; page_size?: number; category_id?: number;
    q?: string; min_price?: number; max_price?: number;
    min_rating?: number; sort?: string
  }) => api.get<PaginatedResponse<Product>>('/products', { params }).then(r => r.data),

  get: (id: number) => api.get<Product>(`/products/${id}`).then(r => r.data),

  create: (data: {
    category_id: number; title: string; description?: string;
    price: number; compare_at_price?: number; quantity: number; weight_g?: number
  }) => api.post<Product>('/products', data).then(r => r.data),

  update: (id: number, data: Partial<{
    category_id: number; title: string; description: string;
    price: number; compare_at_price: number; quantity: number; weight_g: number
  }>) => api.put<Product>(`/products/${id}`, data).then(r => r.data),

  delete: (id: number) => api.delete(`/products/${id}`),

  uploadImage: (productId: number, file: File, isMain = false) => {
    const form = new FormData()
    form.append('file', file)
    form.append('is_main', String(isMain))
    return api.post(`/products/${productId}/images`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data)
  },

  myProducts: (params?: { page?: number; page_size?: number; status?: string }) =>
    api.get<PaginatedResponse<Product>>('/products/seller/my', { params }).then(r => r.data),
}

// ─── Shops ────────────────────────────────────────────────────────────────────
export const shopsApi = {
  create: (data: { name: string; description?: string }) =>
    api.post<Shop>('/shops', data).then(r => r.data),

  getMy: () => api.get<Shop>('/shops/my').then(r => r.data),

  updateMy: (data: { name?: string; description?: string; logo_url?: string }) =>
    api.put<Shop>('/shops/my', data).then(r => r.data),

  get: (id: number) => api.get<Shop>(`/shops/${id}`).then(r => r.data),
}

// ─── Cart ─────────────────────────────────────────────────────────────────────
export const cartApi = {
  get: () => api.get<CartItem[]>('/cart').then(r => r.data),

  add: (product_id: number, quantity = 1) =>
    api.post<CartItem>('/cart', { product_id, quantity }).then(r => r.data),

  update: (item_id: number, quantity: number) =>
    api.patch<CartItem>(`/cart/${item_id}`, { quantity }).then(r => r.data),

  remove: (item_id: number) => api.delete(`/cart/${item_id}`),

  clear: () => api.delete('/cart'),
}

// ─── Orders ───────────────────────────────────────────────────────────────────
export const ordersApi = {
  create: (data: {
    delivery_address: string; city_to: string;
    coupon_code?: string; bonus_to_use?: number
  }) => api.post<Order>('/orders', data).then(r => r.data),

  list: (params?: { page?: number; page_size?: number }) =>
    api.get<PaginatedResponse<Order>>('/orders', { params }).then(r => r.data),

  get: (id: number) => api.get<Order>(`/orders/${id}`).then(r => r.data),

  updateStatus: (id: number, status: string, tracking_number?: string) =>
    api.patch<Order>(`/orders/${id}/status`, { status, tracking_number }).then(r => r.data),
}

// ─── Categories ───────────────────────────────────────────────────────────────
export const categoriesApi = {
  list: () => api.get<Category[]>('/categories').then(r => r.data),
  get: (slug: string) => api.get<Category>(`/categories/${slug}`).then(r => r.data),
}

// ─── Reviews ──────────────────────────────────────────────────────────────────
export const reviewsApi = {
  list: (product_id: number, params?: { page?: number }) =>
    api.get<PaginatedResponse<Review>>(`/reviews/product/${product_id}`, { params }).then(r => r.data),

  create: (product_id: number, data: { rating: number; text?: string }) =>
    api.post<Review>(`/reviews/product/${product_id}`, data).then(r => r.data),
}

// ─── Favorites ────────────────────────────────────────────────────────────────
export const favoritesApi = {
  list: () => api.get<Product[]>('/favorites').then(r => r.data),
  add: (product_id: number) => api.post(`/favorites/${product_id}`),
  remove: (product_id: number) => api.delete(`/favorites/${product_id}`),
}

// ─── Delivery ─────────────────────────────────────────────────────────────────
export const deliveryApi = {
  calculate: (data: { city_from?: string; city_to: string; weight_g?: number }) =>
    api.post<DeliveryCalculation>('/delivery/calculate', data).then(r => r.data),
}

// ─── Reports ──────────────────────────────────────────────────────────────────
export const reportsApi = {
  create: (data: { target_type: string; target_id: number; reason: string }) =>
    api.post<Report>('/reports', data).then(r => r.data),
}

// ─── Admin ────────────────────────────────────────────────────────────────────
export const adminApi = {
  dashboard: () => api.get<DashboardStats>('/admin/dashboard').then(r => r.data),

  // Users
  listUsers: (params?: { page?: number; q?: string; role?: string; is_active?: boolean }) =>
    api.get<PaginatedResponse<User>>('/admin/users', { params }).then(r => r.data),
  updateUser: (id: number, data: { is_active?: boolean; role?: string; is_staff?: boolean }) =>
    api.patch<User>(`/admin/users/${id}`, data).then(r => r.data),

  // Shops
  listShops: (params?: { page?: number; q?: string; is_active?: boolean }) =>
    api.get<PaginatedResponse<Shop>>('/admin/shops', { params }).then(r => r.data),
  updateShop: (id: number, data: { is_active?: boolean; commission_percent?: number | null }) =>
    api.patch<Shop>(`/admin/shops/${id}`, data).then(r => r.data),

  // Products
  listProducts: (params?: { page?: number; status?: string; q?: string }) =>
    api.get<PaginatedResponse<Product>>('/admin/products', { params }).then(r => r.data),
  moderateProduct: (id: number, data: { status: string; moderation_reason?: string }) =>
    api.patch<Product>(`/admin/products/${id}/moderate`, data).then(r => r.data),
  bulkModerate: (product_ids: number[], new_status: string, reason?: string) =>
    api.post('/admin/products/bulk-moderate', product_ids, { params: { new_status, reason } }).then(r => r.data),

  // Orders
  listOrders: (params?: { page?: number; status?: string }) =>
    api.get<PaginatedResponse<Order>>('/admin/orders', { params }).then(r => r.data),
  updateOrderStatus: (id: number, status: string, tracking_number?: string) =>
    api.patch<Order>(`/admin/orders/${id}/status`, { status, tracking_number }).then(r => r.data),
  refundOrder: (id: number) =>
    api.post(`/admin/orders/${id}/refund`).then(r => r.data),

  // Categories
  listCategories: () => api.get<Category[]>('/admin/categories').then(r => r.data),
  createCategory: (data: { name: string; slug: string; parent_id?: number; image?: string; sort_order?: number }) =>
    api.post<Category>('/admin/categories', data).then(r => r.data),
  updateCategory: (id: number, data: Partial<{ name: string; slug: string; parent_id: number; sort_order: number }>) =>
    api.put<Category>(`/admin/categories/${id}`, data).then(r => r.data),
  deleteCategory: (id: number) => api.delete(`/admin/categories/${id}`),

  // Reports
  listReports: (params?: { page?: number; status?: string }) =>
    api.get<PaginatedResponse<Report>>('/admin/reports', { params }).then(r => r.data),
  updateReport: (id: number, data: { status: string; resolution?: string; moderator_id?: number }) =>
    api.patch<Report>(`/admin/reports/${id}`, data).then(r => r.data),

  // Settings
  getSettings: () => api.get<Setting[]>('/admin/settings').then(r => r.data),
  updateSetting: (key: string, value: string) =>
    api.patch<Setting>(`/admin/settings/${key}`, { value }).then(r => r.data),
  bulkUpdateSettings: (settings: Record<string, string>) =>
    api.patch('/admin/settings', { settings }).then(r => r.data),

  // Coupons
  listCoupons: () => api.get<Coupon[]>('/admin/coupons').then(r => r.data),
  createCoupon: (data: Partial<Coupon>) => api.post<Coupon>('/admin/coupons', data).then(r => r.data),
  deleteCoupon: (id: number) => api.delete(`/admin/coupons/${id}`),

  // Moderators
  listModerators: () => api.get<User[]>('/admin/moderators').then(r => r.data),
  assignModerator: (user_id: number) =>
    api.post<User>(`/admin/moderators/${user_id}/assign`).then(r => r.data),
  removeModerator: (user_id: number) =>
    api.post<User>(`/admin/moderators/${user_id}/remove`).then(r => r.data),

  // Referrals
  listReferrals: (params?: { page?: number }) =>
    api.get<PaginatedResponse<Referral>>('/admin/referrals', { params }).then(r => r.data),
  manualBonus: (user_id: number, amount: number, is_cash = false) =>
    api.post('/admin/referrals/manual-bonus', null, { params: { user_id, amount, is_cash } }).then(r => r.data),
}
