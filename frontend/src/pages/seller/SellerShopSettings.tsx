import { useEffect, useState } from 'react'
import { Card, Form, Input, Button, Typography, message, Tag } from 'antd'
import { shopsApi } from '@/api'
import type { Shop } from '@/types'

const { Title, Text } = Typography

export default function SellerShopSettings() {
  const [shop, setShop] = useState<Shop | null>(null)
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  useEffect(() => {
    shopsApi.getMy().then((s) => { setShop(s); form.setFieldsValue(s) })
  }, [])

  const onFinish = async (values: { name: string; description?: string }) => {
    setLoading(true)
    try {
      const updated = await shopsApi.updateMy(values)
      setShop(updated)
      message.success('Настройки сохранены')
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    } finally {
      setLoading(false)
    }
  }

  if (!shop) return null

  return (
    <div style={{ maxWidth: 600 }}>
      <Title level={3}>Настройки магазина</Title>

      <Card style={{ marginBottom: 24 }}>
        <Text>Комиссия платформы: </Text>
        <Tag color="orange">
          {shop.commission_percent ? `${shop.commission_percent}% (индивидуальная)` : 'Глобальная ставка'}
        </Tag>
        <br />
        <Text type="secondary" style={{ fontSize: 12 }}>
          Комиссия устанавливается администрацией платформы и не может быть изменена продавцом.
        </Text>
      </Card>

      <Card title="Информация о магазине">
        <Form form={form} layout="vertical" onFinish={onFinish}>
          <Form.Item name="name" label="Название" rules={[{ required: true }]}>
            <Input size="large" />
          </Form.Item>
          <Form.Item name="description" label="Описание">
            <Input.TextArea rows={4} />
          </Form.Item>
          <Button type="primary" htmlType="submit" loading={loading}>Сохранить</Button>
        </Form>
      </Card>
    </div>
  )
}
