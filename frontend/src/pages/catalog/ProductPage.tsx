import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import {
  Row, Col, Image, Button, Rate, Typography, Tabs, InputNumber,
  Divider, Tag, Spin, message, Form, Input, List, Avatar, Empty
} from 'antd'
import { ShoppingCartOutlined, HeartOutlined, HeartFilled, FlagOutlined } from '@ant-design/icons'
import { productsApi, reviewsApi, favoritesApi, reportsApi } from '@/api'
import type { Product, Review } from '@/types'
import { useCartStore } from '@/store/cartStore'
import { useAuthStore } from '@/store/authStore'
import dayjs from 'dayjs'

const { Title, Text, Paragraph } = Typography

export default function ProductPage() {
  const { id } = useParams<{ id: string }>()
  const [product, setProduct] = useState<Product | null>(null)
  const [reviews, setReviews] = useState<Review[]>([])
  const [isFavorite, setIsFavorite] = useState(false)
  const [quantity, setQuantity] = useState(1)
  const [loading, setLoading] = useState(true)
  const [reviewLoading, setReviewLoading] = useState(false)
  const [selectedImage, setSelectedImage] = useState<string>('')
  const { addItem } = useCartStore()
  const { user } = useAuthStore()
  const [form] = Form.useForm()

  useEffect(() => {
    const productId = parseInt(id!)
    Promise.all([
      productsApi.get(productId),
      reviewsApi.list(productId),
    ]).then(([p, r]) => {
      setProduct(p)
      setReviews(r.items)
      const mainImg = p.images.find((i) => i.is_main) || p.images[0]
      if (mainImg) setSelectedImage(mainImg.url)
    }).catch(() => message.error('Товар не найден'))
      .finally(() => setLoading(false))
  }, [id])

  const handleAddToCart = async () => {
    if (!user) { message.info('Войдите, чтобы добавить в корзину'); return }
    try {
      await addItem(parseInt(id!), quantity)
      message.success('Добавлено в корзину!')
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    }
  }

  const handleFavorite = async () => {
    if (!user) { message.info('Войдите, чтобы добавить в избранное'); return }
    if (isFavorite) {
      await favoritesApi.remove(parseInt(id!))
      setIsFavorite(false)
    } else {
      await favoritesApi.add(parseInt(id!))
      setIsFavorite(true)
    }
  }

  const handleReview = async (values: { rating: number; text: string }) => {
    setReviewLoading(true)
    try {
      const review = await reviewsApi.create(parseInt(id!), values)
      setReviews([review, ...reviews])
      message.success('Отзыв опубликован')
      form.resetFields()
    } catch (e: any) {
      message.error(e.response?.data?.detail || 'Ошибка')
    } finally {
      setReviewLoading(false)
    }
  }

  if (loading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />
  if (!product) return <Empty description="Товар не найден" />

  const discount = product.compare_at_price
    ? Math.round((1 - parseFloat(product.price) / parseFloat(product.compare_at_price)) * 100)
    : 0

  return (
    <Row gutter={[32, 32]}>
      {/* Images */}
      <Col xs={24} md={12}>
        <div style={{ marginBottom: 12 }}>
          <Image
            src={selectedImage || ''}
            alt={product.title}
            style={{ width: '100%', maxHeight: 420, objectFit: 'contain', borderRadius: 12 }}
            fallback="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mN8/5+hHgAHggJ/PchI6QAAAABJRU5ErkJggg=="
          />
        </div>
        {product.images.length > 1 && (
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {product.images.map((img) => (
              <img
                key={img.id}
                src={img.url}
                alt=""
                style={{
                  width: 72, height: 72, objectFit: 'cover', borderRadius: 8, cursor: 'pointer',
                  border: selectedImage === img.url ? '2px solid #f97316' : '2px solid transparent',
                }}
                onClick={() => setSelectedImage(img.url)}
              />
            ))}
          </div>
        )}
      </Col>

      {/* Details */}
      <Col xs={24} md={12}>
        <Title level={2} style={{ marginBottom: 8 }}>{product.title}</Title>

        {product.rating > 0 && (
          <div style={{ marginBottom: 12 }}>
            <Rate disabled value={parseFloat(product.rating)} allowHalf style={{ fontSize: 16 }} />
            <Text type="secondary" style={{ marginLeft: 8 }}>{product.reviews_count} отзывов</Text>
          </div>
        )}

        <div style={{ marginBottom: 16 }}>
          <Text style={{ fontSize: 32, fontWeight: 700, color: '#f97316' }}>
            {parseFloat(product.price).toLocaleString('ru')} ₽
          </Text>
          {product.compare_at_price && (
            <>
              <Text delete type="secondary" style={{ marginLeft: 12, fontSize: 18 }}>
                {parseFloat(product.compare_at_price).toLocaleString('ru')} ₽
              </Text>
              <Tag color="red" style={{ marginLeft: 8 }}>-{discount}%</Tag>
            </>
          )}
        </div>

        <Divider />

        <div style={{ marginBottom: 16 }}>
          <Text>Количество: </Text>
          <InputNumber
            min={1}
            max={product.quantity}
            value={quantity}
            onChange={(v) => setQuantity(v || 1)}
            style={{ marginLeft: 8 }}
          />
          <Text type="secondary" style={{ marginLeft: 12 }}>
            В наличии: {product.quantity} шт.
          </Text>
        </div>

        <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
          <Button
            type="primary" size="large" icon={<ShoppingCartOutlined />}
            onClick={handleAddToCart}
            disabled={product.quantity === 0}
            style={{ flex: 1 }}
          >
            {product.quantity === 0 ? 'Нет в наличии' : 'В корзину'}
          </Button>
          <Button
            size="large" icon={isFavorite ? <HeartFilled style={{ color: '#ff4d4f' }} /> : <HeartOutlined />}
            onClick={handleFavorite}
          />
        </div>

        <div style={{ background: '#f9f9f9', borderRadius: 8, padding: 16 }}>
          <Text type="secondary">✅ Бесплатный возврат в течение 30 дней</Text><br />
          <Text type="secondary">🚚 Доставка СДЭК по всей России</Text><br />
          <Text type="secondary">🔒 Безопасная оплата через ЮKassa</Text>
        </div>
      </Col>

      {/* Tabs: description + reviews */}
      <Col xs={24}>
        <Tabs
          items={[
            {
              key: 'desc',
              label: 'Описание',
              children: (
                <Paragraph style={{ fontSize: 15, lineHeight: 1.8 }}>
                  {product.description || 'Описание отсутствует.'}
                </Paragraph>
              ),
            },
            {
              key: 'reviews',
              label: `Отзывы (${reviews.length})`,
              children: (
                <div>
                  {user && (
                    <Card style={{ marginBottom: 24 }} title="Написать отзыв">
                      <Form form={form} onFinish={handleReview} layout="vertical">
                        <Form.Item name="rating" label="Оценка" rules={[{ required: true }]}>
                          <Rate />
                        </Form.Item>
                        <Form.Item name="text" label="Текст отзыва">
                          <Input.TextArea rows={3} />
                        </Form.Item>
                        <Button type="primary" htmlType="submit" loading={reviewLoading}>
                          Опубликовать
                        </Button>
                      </Form>
                    </Card>
                  )}
                  {reviews.length === 0 ? (
                    <Empty description="Отзывов пока нет. Будьте первым!" />
                  ) : (
                    <List
                      dataSource={reviews}
                      renderItem={(r) => (
                        <List.Item>
                          <List.Item.Meta
                            avatar={<Avatar>{r.user.full_name[0]}</Avatar>}
                            title={
                              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                                <Text strong>{r.user.full_name}</Text>
                                <Rate disabled value={r.rating} style={{ fontSize: 12 }} />
                                <Text type="secondary" style={{ fontSize: 12 }}>
                                  {dayjs(r.created_at).format('DD.MM.YYYY')}
                                </Text>
                              </div>
                            }
                            description={r.text}
                          />
                        </List.Item>
                      )}
                    />
                  )}
                </div>
              ),
            },
          ]}
        />
      </Col>
    </Row>
  )
}
