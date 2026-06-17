import { useEffect, Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider, Spin } from 'antd'
import ruRU from 'antd/locale/ru_RU'
import { useAuthStore } from './store/authStore'
import MainLayout from './components/layout/MainLayout'
import AdminLayout from './components/layout/AdminLayout'
import ProtectedRoute from './components/common/ProtectedRoute'

// Public pages
const HomePage = lazy(() => import('./pages/catalog/HomePage'))
const CatalogPage = lazy(() => import('./pages/catalog/CatalogPage'))
const ProductPage = lazy(() => import('./pages/catalog/ProductPage'))
const LoginPage = lazy(() => import('./pages/auth/LoginPage'))
const RegisterPage = lazy(() => import('./pages/auth/RegisterPage'))
const CartPage = lazy(() => import('./pages/buyer/CartPage'))
const CheckoutPage = lazy(() => import('./pages/buyer/CheckoutPage'))
const OrdersPage = lazy(() => import('./pages/buyer/OrdersPage'))
const OrderDetailPage = lazy(() => import('./pages/buyer/OrderDetailPage'))
const FavoritesPage = lazy(() => import('./pages/buyer/FavoritesPage'))
const ProfilePage = lazy(() => import('./pages/buyer/ProfilePage'))
const ReferralPage = lazy(() => import('./pages/buyer/ReferralPage'))

// Seller pages
const SellerDashboard = lazy(() => import('./pages/seller/SellerDashboard'))
const SellerProducts = lazy(() => import('./pages/seller/SellerProducts'))
const SellerOrders = lazy(() => import('./pages/seller/SellerOrders'))
const SellerShopSettings = lazy(() => import('./pages/seller/SellerShopSettings'))

// Admin pages
const AdminDashboard = lazy(() => import('./pages/admin/AdminDashboard'))
const AdminUsers = lazy(() => import('./pages/admin/AdminUsers'))
const AdminShops = lazy(() => import('./pages/admin/AdminShops'))
const AdminProducts = lazy(() => import('./pages/admin/AdminProducts'))
const AdminOrders = lazy(() => import('./pages/admin/AdminOrders'))
const AdminCategories = lazy(() => import('./pages/admin/AdminCategories'))
const AdminReports = lazy(() => import('./pages/admin/AdminReports'))
const AdminSettings = lazy(() => import('./pages/admin/AdminSettings'))
const AdminCoupons = lazy(() => import('./pages/admin/AdminCoupons'))
const AdminModerators = lazy(() => import('./pages/admin/AdminModerators'))
const AdminReferrals = lazy(() => import('./pages/admin/AdminReferrals'))

const antdTheme = {
  token: {
    colorPrimary: '#f97316',
    borderRadius: 8,
    fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
  },
}

function App() {
  const { fetchMe, accessToken } = useAuthStore()

  useEffect(() => {
    if (accessToken) {
      fetchMe()
    }
  }, [])

  return (
    <ConfigProvider locale={ruRU} theme={antdTheme}>
      <BrowserRouter>
        <Suspense fallback={<div className="flex items-center justify-center h-screen"><Spin size="large" /></div>}>
          <Routes>
            {/* Public routes */}
            <Route element={<MainLayout />}>
              <Route path="/" element={<HomePage />} />
              <Route path="/catalog" element={<CatalogPage />} />
              <Route path="/products/:id" element={<ProductPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Buyer protected */}
              <Route element={<ProtectedRoute />}>
                <Route path="/cart" element={<CartPage />} />
                <Route path="/checkout" element={<CheckoutPage />} />
                <Route path="/orders" element={<OrdersPage />} />
                <Route path="/orders/:id" element={<OrderDetailPage />} />
                <Route path="/favorites" element={<FavoritesPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/referral" element={<ReferralPage />} />
              </Route>

              {/* Seller protected */}
              <Route element={<ProtectedRoute roles={['seller', 'superadmin']} />}>
                <Route path="/seller" element={<SellerDashboard />} />
                <Route path="/seller/products" element={<SellerProducts />} />
                <Route path="/seller/orders" element={<SellerOrders />} />
                <Route path="/seller/shop" element={<SellerShopSettings />} />
              </Route>
            </Route>

            {/* Admin routes */}
            <Route
              path="/admin"
              element={
                <ProtectedRoute roles={['moderator', 'superadmin']}>
                  <AdminLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<AdminDashboard />} />
              <Route path="users" element={<AdminUsers />} />
              <Route path="shops" element={<AdminShops />} />
              <Route path="products" element={<AdminProducts />} />
              <Route path="orders" element={<AdminOrders />} />
              <Route path="categories" element={<AdminCategories />} />
              <Route path="reports" element={<AdminReports />} />
              <Route path="settings" element={<AdminSettings />} />
              <Route path="coupons" element={<AdminCoupons />} />
              <Route path="moderators" element={<AdminModerators />} />
              <Route path="referrals" element={<AdminReferrals />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </ConfigProvider>
  )
}

export default App
