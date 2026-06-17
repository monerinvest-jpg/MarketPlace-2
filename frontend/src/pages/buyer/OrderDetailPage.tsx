import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  Card, Typography, Tag, Steps, Divider, Spin, Empty,
  Descriptions, Button, message
} from 'antd'
import { ordersApi } from '@/api'
import type { Order } from '@/types'
import dayjs from 'dayjs'

const { Title, Text } = Typography

const statusLabels: Record<string, string> = {
  pending_payment: 'Ожидает оплаты',
  paid: 'Оплачен',
  processing: 'В обработке',
  shipped: 'Отправлен',
  delivered: 'Доставлен',
  completed: 'Завершён',
  cancelled: 'Отменён',
  refunded: 'Возврат',
}

const statusColors: Record<string, string> = {
  pending_payment: 'orange', paid: 'blue', processing: 'geekblue',
  shipped: 'cyan', delivered: 'green', completed: 'success',
  cancelled: 'red', refunded: 'purple',
}

const stepOrder = ['pending_payment', 'paid', 'processing', 'shipped', 'delivered', 'completed']

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>()
  const [order, setOrder] = useState<Order | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    ordersApi.get(parseInt(id!))
      .then(setOrder)
      .catch(() => message.error('Заказ не найден'))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <Spin size="large" style={{ display: 'block', margin: 80 }} />
  if (!order) return <Empty description="Заказ не найден" />

  const currentStep = stepOrder.indexOf(order.status)
  const isCancelled = order.status === 'cancelled' || order.status === 'refunded'

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Title level={3}>Заказ #{order.id}</Title>
      <Text type="secondary">{dayjs(order.created_at).format('DD.MM.YYYY HH:mm')}</Text>

      <Card style={{ marginTop: 16, marginBottom: 16 }}>
        {isCancelled ? (
          <Tag color={statusColors[order.status]} style={{ fontSize: 14, padding: '4px 12px' }}>
            {statusLabels[order.status]}
          </Tag>
        ) : (
          <Steps
            current={currentStep}
            size="small"
            items={stepOrder.map((s) => ({ title: statusLabels[s] }))}
          />
        )}
      </Card>

      <Card title="Товары" style={{ marginBottom: 16 }}>
        {order.items.map((item) => {
          const img = item.product.images.find((i) => i.is_main) || item.product.images[0]
          return (
            <div key={item.id} style={{ display: 'flex', gap: 12, alignItems: 'center', marginBottom: 12 }}>
              <Link to={`/products/${item.product_id}`}>
                {img ? (
                  <img src={img.url} alt="" style={{ width: 56, height: 56, objectFit: 'cover', borderRadius: 8 }} />
                ) : (
                  <div style={{ width: 56, height: 56, background: '#f5f5f5', borderRadius: 8 }} />
                )}
              </Link>
              <div style={{ flex: 1 }}>
                <Text>{item.product.title}</Text><br />
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {item.quantity} × {parseFloat(item.price_at_time).toLocaleString('ru')} ₽
                </Text>
              </div>
              <Text strong>{(parseFloat(item.price_at_time) * item.quantity).toLocaleString('ru')} ₽</Text>
            </div>
          )
        })}
      </Card>

      <Card title="Доставка" style={{ marginBottom: 16 }}>
        <Descriptions column={1} size="small">
          <Descriptions.Item label="Адрес">{order.delivery_address}</Descriptions.Item>
          {order.delivery_info?.tracking_number && (
            <Descriptions.Item label="Трек-номер">{order.delivery_info.tracking_number}</Descriptions.Item>
          )}
          {order.delivery_info && (
            <Descriptions.Item label="Срок доставки">{order.delivery_info.estimated_days} дн.</Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      <Card title="Оплата">
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
          <Text>Сумма товаров:</Text><Text>{parseFloat(order.subtotal).toLocaleString('ru')} ₽</Text>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
          <Text>Доставка:</Text><Text>{parseFloat(order.delivery_cost).toLocaleString('ru')} ₽</Text>
        </div>
        {parseFloat(order.bonus_used) > 0 && (
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <Text>Бонусы:</Text><Text style={{ color: '#52c41a' }}>−{parseFloat(order.bonus_used).toLocaleString('ru')} ₽</Text>
          </div>
        )}
        {parseFloat(order.coupon_discount) > 0 && (
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
            <Text>Скидка по купону:</Text><Text style={{ color: '#52c41a' }}>−{parseFloat(order.coupon_discount).toLocaleString('ru')} ₽</Text>
          </div>
        )}
        <Divider />
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <Text strong style={{ fontSize: 18 }}>Итого:</Text>
          <Text strong style={{ fontSize: 18, color: '#f97316' }}>
            {parseFloat(order.total_price).toLocaleString('ru')} ₽
          </Text>
        </div>
        {order.payment?.confirmation_url && order.status === 'pending_payment' && (
          <Button type="primary" block style={{ marginTop: 16 }} href={order.payment.confirmation_url}>
            Перейти к оплате
          </Button>
        )}
      </Card>
    </div>
  )
}
