import { useState } from 'react'
import { Card, Form, Input, Button, Typography, message, Descriptions, Tag, Divider, List } from 'antd'
import { useAuthStore } from '@/store/authStore'
import { usersApi } from '@/api'
import { useEffect } from 'react'

const { Title, Text } = Typography

const roleLabels: Record<string, string> = {
  buyer: 'Покупатель', seller: 'Продавец', moderator: 'Модератор', superadmin: 'Супер-администратор',
}

export default function ProfilePage() {
  const { user, fetchMe } = useAuthStore()
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()
  const [balanceHistory, setBalanceHistory] = useState<any[]>([])

  useEffect(() => {
    usersApi.getBalanceHistory().then(setBalanceHistory).catch(() => {})
  }, [])

  if (!user) return null

  const onFinish = async (values: any) => {
    setLoading(true)
    try {
      await usersApi.updateProfile({
        full_name: values.full_name,
        phone: values.phone,
        password: values.password || undefined,
      })
      await fetchMe()
      message.success('Профиль обновлён')
      form.setFieldValue('password', '')
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 700, margin: '0 auto' }}>
      <Title level={3}>Профиль</Title>

      <Card style={{ marginBottom: 24 }}>
        <Descriptions column={1}>
          <Descriptions.Item label="Email">{user.email}</Descriptions.Item>
          <Descriptions.Item label="Роль"><Tag color="blue">{roleLabels[user.role]}</Tag></Descriptions.Item>
          <Descriptions.Item label="Реферальный код">
            <Text copyable>{user.referral_code}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="Баланс бонусов">
            <Text strong style={{ color: '#52c41a' }}>{parseFloat(user.bonus_balance).toLocaleString('ru')} ₽</Text>
          </Descriptions.Item>
          {user.role === 'seller' && (
            <Descriptions.Item label="Баланс продавца">
              <Text strong style={{ color: '#f97316' }}>{parseFloat(user.balance).toLocaleString('ru')} ₽</Text>
            </Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      <Card title="Редактировать профиль" style={{ marginBottom: 24 }}>
        <Form
          form={form} layout="vertical" onFinish={onFinish}
          initialValues={{ full_name: user.full_name, phone: user.phone }}
        >
          <Form.Item name="full_name" label="Имя и фамилия" rules={[{ required: true }]}>
            <Input size="large" />
          </Form.Item>
          <Form.Item name="phone" label="Телефон">
            <Input size="large" />
          </Form.Item>
          <Form.Item name="password" label="Новый пароль (оставьте пустым, чтобы не менять)">
            <Input.Password size="large" />
          </Form.Item>
          <Button type="primary" htmlType="submit" loading={loading}>Сохранить</Button>
        </Form>
      </Card>

      {balanceHistory.length > 0 && (
        <Card title="История операций">
          <List
            dataSource={balanceHistory}
            renderItem={(tx: any) => (
              <List.Item>
                <div style={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                  <Text>{tx.description}</Text>
                  <Text strong style={{ color: tx.change > 0 ? '#52c41a' : '#ff4d4f' }}>
                    {tx.change > 0 ? '+' : ''}{tx.change} ₽
                  </Text>
                </div>
              </List.Item>
            )}
          />
        </Card>
      )}
    </div>
  )
}
