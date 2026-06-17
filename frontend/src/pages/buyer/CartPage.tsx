import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Table, Button, InputNumber, Typography, Card, Image,
  Empty, Divider, Space, message, Popconfirm
} from 'antd'
import { DeleteOutlined, ShoppingOutlined } from '@ant-design/icons'
import { useCartStore } from '@/store/cartStore'

const { Title, Text } = Typography

export default function CartPage() {
  const { items, loading, fetchCart, updateItem, removeItem, totalPrice } = useCartStore()
  const navigate = useNavigate()

  useEffect(() => { fetchCart() }, [])

  if (loading) return null

  if (items.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: 80 }}>
        <Empty description="Корзина пуста">
          <Link to="/catalog"><Button type="primary">Перейти в каталог</Button></Link>
        </Empty>
      </div>
    )
  }

  return (
    <div>
      <Title level={3}>Корзина ({items.length})</Title>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 24 }}>
        <div>
          {items.map((item) => {
            const img = item.product.images.find((i) => i.is_main) || item.product.images[0]
            return (
              <Card key={item.id} style={{ marginBottom: 12 }} bodyStyle={{ padding: 16 }}>
                <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
                  <Link to={`/products/${item.product_id}`}>
                    {img ? (
                      <img src={img.url} alt="" style={{ width: 80, height: 80, objectFit: 'cover', borderRadius: 8 }} />
                    ) : (
                      <div style={{ width: 80, height: 80, background: '#f5f5f5', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>🛍️</div>
                    )}
                  </Link>
                  <div style={{ flex: 1 }}>
                    <Link to={`/products/${item.product_id}`}>
                      <Text strong>{item.product.title}</Text>
                    </Link>
                    <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 16 }}>
                      <InputNumber
                        min={1} max={item.product.quantity}
                        value={item.quantity}
                        onChange={(v) => v && updateItem(item.id, v)}
                        size="small"
                      />
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        × {parseFloat(item.product.price).toLocaleString('ru')} ₽
                      </Text>
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <Text strong style={{ color: '#f97316', fontSize: 18 }}>
                      {(parseFloat(item.product.price) * item.quantity).toLocaleString('ru')} ₽
                    </Text>
                    <br />
                    <Popconfirm title="Удалить из корзины?" onConfirm={() => removeItem(item.id)}>
                      <Button type="text" danger size="small" icon={<DeleteOutlined />} style={{ marginTop: 4 }} />
                    </Popconfirm>
                  </div>
                </div>
              </Card>
            )
          })}
        </div>

        {/* Order summary */}
        <Card title="Итого">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
            <Text>Товары ({items.length}):</Text>
            <Text>{totalPrice().toLocaleString('ru')} ₽</Text>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
            <Text>Доставка:</Text>
            <Text type="secondary">рассчитается при оформлении</Text>
          </div>
          <Divider />
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
            <Text strong style={{ fontSize: 18 }}>Итого:</Text>
            <Text strong style={{ fontSize: 18, color: '#f97316' }}>
              {totalPrice().toLocaleString('ru')} ₽
            </Text>
          </div>
          <Button
            type="primary" size="large" block icon={<ShoppingOutlined />}
            onClick={() => navigate('/checkout')}
          >
            Оформить заказ
          </Button>
        </Card>
      </div>
    </div>
  )
}
