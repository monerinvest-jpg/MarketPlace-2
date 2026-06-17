import { Outlet, Link, useNavigate } from 'react-router-dom'
import { Layout, Menu, Button, Input, Badge, Avatar, Dropdown, Space } from 'antd'
import {
  ShoppingCartOutlined, UserOutlined, SearchOutlined,
  ShopOutlined, LogoutOutlined, HeartOutlined,
} from '@ant-design/icons'
import { useAuthStore } from '@/store/authStore'
import { useCartStore } from '@/store/cartStore'
import { useEffect, useState } from 'react'
import { useNavigate as useNav } from 'react-router-dom'

const { Header, Content, Footer } = Layout

export default function MainLayout() {
  const { user, logout } = useAuthStore()
  const { fetchCart, totalItems } = useCartStore()
  const navigate = useNavigate()
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    if (user) fetchCart()
  }, [user])

  const handleSearch = () => {
    if (searchQuery.trim()) {
      navigate(`/catalog?q=${encodeURIComponent(searchQuery.trim())}`)
    }
  }

  const userMenuItems = [
    { key: 'profile', label: <Link to="/profile">Профиль</Link>, icon: <UserOutlined /> },
    { key: 'orders', label: <Link to="/orders">Мои заказы</Link> },
    { key: 'favorites', label: <Link to="/favorites">Избранное</Link>, icon: <HeartOutlined /> },
    { key: 'referral', label: <Link to="/referral">Реферальная программа</Link> },
    ...(user?.role === 'seller' || user?.role === 'superadmin'
      ? [{ key: 'seller', label: <Link to="/seller">Личный кабинет продавца</Link>, icon: <ShopOutlined /> }]
      : []),
    ...(user?.role === 'moderator' || user?.role === 'superadmin'
      ? [{ key: 'admin', label: <Link to="/admin">Админ-панель</Link> }]
      : []),
    { type: 'divider' as const },
    {
      key: 'logout',
      label: 'Выйти',
      icon: <LogoutOutlined />,
      danger: true,
      onClick: () => { logout(); navigate('/') },
    },
  ]

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          position: 'sticky', top: 0, zIndex: 100,
          background: '#fff', padding: '0 24px',
          display: 'flex', alignItems: 'center', gap: 16,
          boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
        }}
      >
        {/* Logo */}
        <Link to="/" style={{ fontSize: 22, fontWeight: 700, color: '#f97316', whiteSpace: 'nowrap' }}>
          🛍️ Marketplace
        </Link>

        {/* Search */}
        <Input.Search
          placeholder="Поиск товаров..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onSearch={handleSearch}
          style={{ flex: 1, maxWidth: 600 }}
          size="large"
        />

        {/* Nav */}
        <Space size={8}>
          <Link to="/catalog">
            <Button type="text">Каталог</Button>
          </Link>

          {user ? (
            <>
              <Link to="/cart">
                <Badge count={totalItems()} size="small">
                  <Button type="text" icon={<ShoppingCartOutlined style={{ fontSize: 20 }} />} />
                </Badge>
              </Link>
              <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
                <Avatar style={{ background: '#f97316', cursor: 'pointer' }}>
                  {user.full_name[0]?.toUpperCase()}
                </Avatar>
              </Dropdown>
            </>
          ) : (
            <>
              <Link to="/login"><Button>Войти</Button></Link>
              <Link to="/register"><Button type="primary">Регистрация</Button></Link>
            </>
          )}
        </Space>
      </Header>

      <Content style={{ padding: '24px', maxWidth: 1280, margin: '0 auto', width: '100%' }}>
        <Outlet />
      </Content>

      <Footer style={{ textAlign: 'center', background: '#fff', borderTop: '1px solid #f0f0f0' }}>
        © {new Date().getFullYear()} Marketplace. Все права защищены.
      </Footer>
    </Layout>
  )
}
