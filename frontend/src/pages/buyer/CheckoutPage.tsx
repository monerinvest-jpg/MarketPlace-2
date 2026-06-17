import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Form, Input, Button, Card, Typography, Divider, message,
  Steps, InputNumber, Spin, Alert
} from 'antd'
import { useCartStore } from '@/store/cartStore'
import { useAuthStore } from '@/store/authStore'
import { ordersApi, deliveryApi } from '@/api'
import type { DeliveryCalculation } from '@/types'

const { Title, Text } = Typography

export default function CheckoutPage() {
  const { items, totalPrice, fetchCart } = useCartStore()
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const [form] = Form.useForm()
  const [delivery, setDelivery] = useState<DeliveryCalculation | null>(null)
  const [calculating, setCalculating] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [couponCode, setCouponCode] = useState('')
  const [bonusToUse, setBonusToUse] = useState(0)

  useEffect(() => { fetchCart() }, [])

  const totalWeight = items.reduce((sum, i) => sum + i.product.weight_g * i.quantity, 0)
  const maxBonus = parseFloat(user?.bonus_balance || '0')

  const handleCalculateDelivery = async (city: string) => {
    if (!city) return
    setCalculating(true)
    try {
      const rate = await deliveryApi.calculate({ city_to: city, weight_g: totalWeight })
      setDelivery(rate)
    } catch {
      message.error('Не удалось рассчитать доставку')
    } finally {
      setCalculating(false)
    }
  }

  const handleSubmit = async (values: { delivery_address: string; city_to: string }) => {
    setSubmitting(true)
    try {
      const order = await ordersApi.create({
        delivery_address: values.delivery_address,
        city_to: values.city_to,
        coupon_code: couponCode || undefined,
        bonus_to_use: bonusToUse || undefined,
      })
      message.success('Заказ создан!')
      if (order.payment?.confirmation_url) {
        window.location.href = order.payment.confirmation_url
      } else {
        navigate(`/orders/${order.id}`)
      }
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка создания заказа')
    } finally {
      setSubmitting(false)
    }
  }

  if (items.length === 0) {
    return <Alert message="Корзина пуста" type="warning" showIcon />
  }

  const subtotal = totalPrice()
  const deliveryCost = delivery ? parseFloat(delivery.cost) : 0
  const total = Math.max(subtotal + deliveryCost - bonusToUse, 0)

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Title level={3}>Оформление заказа</Title>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 24 }}>
        <Card title="Адрес доставки">
          <Form form={form} layout="vertical" onFinish={handleSubmit} requiredMark={false}>
            <Form.Item
              name="city_to" label="Город"
              rules={[{ required: true, message: 'Укажите город' }]}
            >
              <Input
                placeholder="Например: Санкт-Петербург"
                onBlur={(e) => handleCalculateDelivery(e.target.value)}
              />
            </Form.Item>
            <Form.Item
              name="delivery_address" label="Полный адрес"
              rules={[{ required: true, message: 'Укажите адрес доставки' }]}
            >
              <Input.TextArea rows={3} placeholder="Улица, дом, квартира, индекс" />
            </Form.Item>

            {calculating && <Spin size="small" />}
            {delivery && (
              <Alert
                style={{ marginBottom: 16 }}
                type="info"
                showIcon
                message={`Доставка СДЭК: ${parseFloat(delivery.cost).toLocaleString('ru')} ₽, ${delivery.estimated_days} дн.`}
              />
            )}

            <Form.Item label="Промокод">
              <Input
                placeholder="Введите код купона"
                value={couponCode}
                onChange={(e) => setCouponCode(e.target.value)}
              />
            </Form.Item>

            {maxBonus > 0 && (
              <Form.Item label={`Использовать бонусы (доступно: ${maxBonus.toLocaleString('ru')} ₽)`}>
                <InputNumber
                  min={0} max={maxBonus} style={{ width: '100%' }}
                  value={bonusToUse}
                  onChange={(v) => setBonusToUse(v || 0)}
                />
              </Form.Item>
            )}

            <Button type="primary" htmlType="submit" size="large" block loading={submitting}>
              Перейти к оплате
            </Button>
          </Form>
        </Card>

        <Card title="Ваш заказ">
          {items.map((item) => (
            <div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
              <Text style={{ fontSize: 13 }}>{item.product.title} × {item.quantity}</Text>
              <Text style={{ fontSize: 13 }}>{(parseFloat(item.product.price) * item.quantity).toLocaleString('ru')} ₽</Text>
            </div>
          ))}
          <Divider />
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <Text>Сумма товаров:</Text>
            <Text>{subtotal.toLocaleString('ru')} ₽</Text>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <Text>Доставка:</Text>
            <Text>{delivery ? `${deliveryCost.toLocaleString('ru')} ₽` : '—'}</Text>
          </div>
          {bonusToUse > 0 && (
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
              <Text>Бонусы:</Text>
              <Text style={{ color: '#52c41a' }}>−{bonusToUse.toLocaleString('ru')} ₽</Text>
            </div>
          )}
          <Divider />
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <Text strong style={{ fontSize: 18 }}>Итого:</Text>
            <Text strong style={{ fontSize: 18, color: '#f97316' }}>
              {total.toLocaleString('ru')} ₽
            </Text>
          </div>
        </Card>
      </div>
    </div>
  )
}
