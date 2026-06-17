import { useEffect, useState } from 'react'
import { Table, Tag, Button, Modal, Input, message, Typography } from 'antd'
import { ordersApi } from '@/api'
import type { Order } from '@/types'
import dayjs from 'dayjs'

const { Title } = Typography

const statusLabels: Record<string, { label: string; color: string }> = {
  pending_payment: { label: 'Ожидает оплаты', color: 'orange' },
  paid: { label: 'Оплачен', color: 'blue' },
  processing: { label: 'В обработке', color: 'geekblue' },
  shipped: { label: 'Отправлен', color: 'cyan' },
  delivered: { label: 'Доставлен', color: 'green' },
  completed: { label: 'Завершён', color: 'success' },
  cancelled: { label: 'Отменён', color: 'red' },
  refunded: { label: 'Возврат', color: 'purple' },
}

export default function SellerOrders() {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState(true)
  const [trackModal, setTrackModal] = useState<{ open: boolean; orderId?: number }>({ open: false })
  const [trackingNumber, setTrackingNumber] = useState('')

  const loadOrders = () => {
    setLoading(true)
    ordersApi.list({ page_size: 50 }).then((res) => setOrders(res.items)).finally(() => setLoading(false))
  }

  useEffect(() => { loadOrders() }, [])

  const handleStatusChange = async (orderId: number, status: string, tracking?: string) => {
    try {
      await ordersApi.updateStatus(orderId, status, tracking)
      message.success('Статус обновлён')
      loadOrders()
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    }
  }

  const handleShip = (orderId: number) => {
    setTrackModal({ open: true, orderId })
    setTrackingNumber('')
  }

  const confirmShip = async () => {
    if (trackModal.orderId) {
      await handleStatusChange(trackModal.orderId, 'shipped', trackingNumber)
      setTrackModal({ open: false })
    }
  }

  return (
    <div>
      <Title level={3}>Заказы</Title>
      <Table
        loading={loading}
        dataSource={orders}
        rowKey="id"
        columns={[
          { title: '№', dataIndex: 'id', width: 60 },
          { title: 'Дата', dataIndex: 'created_at', render: (v) => dayjs(v).format('DD.MM.YYYY HH:mm') },
          { title: 'Сумма', dataIndex: 'total_price', render: (v) => `${parseFloat(v).toLocaleString('ru')} ₽` },
          {
            title: 'Статус', dataIndex: 'status',
            render: (s) => <Tag color={statusLabels[s]?.color}>{statusLabels[s]?.label}</Tag>,
          },
          {
            title: 'Действия',
            render: (_, order) => (
              <>
                {order.status === 'paid' && (
                  <Button size="small" onClick={() => handleStatusChange(order.id, 'processing')}>
                    В обработку
                  </Button>
                )}
                {order.status === 'processing' && (
                  <Button size="small" type="primary" onClick={() => handleShip(order.id)}>
                    Отправить
                  </Button>
                )}
              </>
            ),
          },
        ]}
      />

      <Modal
        title="Укажите трек-номер"
        open={trackModal.open}
        onCancel={() => setTrackModal({ open: false })}
        onOk={confirmShip}
      >
        <Input
          placeholder="Трек-номер СДЭК"
          value={trackingNumber}
          onChange={(e) => setTrackingNumber(e.target.value)}
        />
      </Modal>
    </div>
  )
}
