import { useEffect, useState } from 'react'
import { Table, InputNumber, Switch, Typography, message, Input, Space, Button } from 'antd'
import { adminApi } from '@/api'
import type { Shop } from '@/types'

const { Title } = Typography

export default function AdminShops() {
  const [shops, setShops] = useState<Shop[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [editingCommission, setEditingCommission] = useState<Record<number, number | null>>({})

  const load = () => {
    setLoading(true)
    adminApi.listShops({ page, q: q || undefined })
      .then((res) => { setShops(res.items); setTotal(res.total) })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [page])

  const handleToggleActive = async (shop: Shop) => {
    const updated = await adminApi.updateShop(shop.id, { is_active: !shop.is_active })
    setShops(shops.map((s) => (s.id === shop.id ? updated : s)))
    message.success(updated.is_active ? 'Магазин активирован' : 'Магазин заблокирован')
  }

  const handleSaveCommission = async (shop: Shop) => {
    const value = editingCommission[shop.id]
    try {
      const updated = await adminApi.updateShop(shop.id, { commission_percent: value })
      setShops(shops.map((s) => (s.id === shop.id ? updated : s)))
      message.success('Комиссия обновлена')
      const newEditing = { ...editingCommission }
      delete newEditing[shop.id]
      setEditingCommission(newEditing)
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    }
  }

  return (
    <div>
      <Title level={3}>Магазины</Title>
      <Input.Search
        placeholder="Поиск по названию"
        onSearch={(v) => { setQ(v); setPage(1); load() }}
        style={{ width: 280, marginBottom: 16 }}
      />

      <Table
        loading={loading}
        dataSource={shops}
        rowKey="id"
        pagination={{ current: page, total, pageSize: 20, onChange: setPage, showSizeChanger: false }}
        columns={[
          { title: 'ID', dataIndex: 'id', width: 60 },
          { title: 'Название', dataIndex: 'name' },
          { title: 'Рейтинг', dataIndex: 'rating' },
          { title: 'Продаж', dataIndex: 'total_sales' },
          {
            title: 'Комиссия, %',
            render: (_, shop) => {
              const isEditing = shop.id in editingCommission
              const currentValue = isEditing
                ? editingCommission[shop.id]
                : shop.commission_percent ? parseFloat(shop.commission_percent) : null

              return (
                <Space>
                  <InputNumber
                    min={0} max={100} placeholder="Глобальная"
                    value={currentValue}
                    onChange={(v) => setEditingCommission({ ...editingCommission, [shop.id]: v })}
                    style={{ width: 100 }}
                  />
                  {isEditing && (
                    <Button size="small" type="primary" onClick={() => handleSaveCommission(shop)}>
                      ✓
                    </Button>
                  )}
                </Space>
              )
            },
          },
          {
            title: 'Активен', dataIndex: 'is_active',
            render: (active, shop) => <Switch checked={active} onChange={() => handleToggleActive(shop)} />,
          },
        ]}
      />
    </div>
  )
}
