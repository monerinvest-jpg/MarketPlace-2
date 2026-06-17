import { useEffect, useState } from 'react'
import { Table, Button, Input, message, Typography, Popconfirm, Space } from 'antd'
import { adminApi } from '@/api'
import type { User } from '@/types'

const { Title } = Typography

export default function AdminModerators() {
  const [moderators, setModerators] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [searchResults, setSearchResults] = useState<User[]>([])
  const [searching, setSearching] = useState(false)

  const load = () => {
    setLoading(true)
    adminApi.listModerators().then(setModerators).finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleSearch = async (q: string) => {
    if (!q.trim()) { setSearchResults([]); return }
    setSearching(true)
    try {
      const res = await adminApi.listUsers({ q, page: 1 })
      setSearchResults(res.items.filter((u) => u.role !== 'moderator' && u.role !== 'superadmin'))
    } finally {
      setSearching(false)
    }
  }

  const handleAssign = async (userId: number) => {
    await adminApi.assignModerator(userId)
    message.success('Назначен модератором')
    setSearchResults(searchResults.filter((u) => u.id !== userId))
    load()
  }

  const handleRemove = async (userId: number) => {
    await adminApi.removeModerator(userId)
    message.success('Права модератора отозваны')
    load()
  }

  return (
    <div>
      <Title level={3}>Модераторы</Title>

      <div style={{ marginBottom: 24 }}>
        <Title level={5}>Назначить нового модератора</Title>
        <Input.Search
          placeholder="Поиск пользователя по email или имени"
          onSearch={handleSearch}
          loading={searching}
          style={{ width: 360 }}
        />
        {searchResults.length > 0 && (
          <Table
            style={{ marginTop: 12 }}
            dataSource={searchResults}
            rowKey="id"
            pagination={false}
            size="small"
            columns={[
              { title: 'Имя', dataIndex: 'full_name' },
              { title: 'Email', dataIndex: 'email' },
              { title: 'Роль', dataIndex: 'role' },
              {
                title: '', render: (_, u) => (
                  <Button size="small" type="primary" onClick={() => handleAssign(u.id)}>
                    Назначить модератором
                  </Button>
                ),
              },
            ]}
          />
        )}
      </div>

      <Title level={5}>Текущие модераторы</Title>
      <Table
        loading={loading}
        dataSource={moderators}
        rowKey="id"
        columns={[
          { title: 'Имя', dataIndex: 'full_name' },
          { title: 'Email', dataIndex: 'email' },
          {
            title: 'Действия',
            render: (_, m) => (
              <Popconfirm title="Отозвать права модератора?" onConfirm={() => handleRemove(m.id)}>
                <Button danger size="small">Отозвать</Button>
              </Popconfirm>
            ),
          },
        ]}
      />
    </div>
  )
}
