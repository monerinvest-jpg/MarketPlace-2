# 🛍️ Marketplace — Wildberries × Etsy

Полнофункциональный маркетплейс с прямыми продавцами, реферальной программой,
гибкими комиссиями и полной админ-панелью. Backend на FastAPI (async),
frontend на React + TypeScript, очереди на Celery + Redis, БД — MySQL 8.

---

## 📐 Архитектура

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Frontend   │ ───▶ │   Backend    │ ───▶ │   MySQL 8   │
│  React+Vite  │      │   FastAPI    │      │             │
│  (nginx:3000)│ ◀─── │  (Uvicorn)   │ ◀─── │             │
└─────────────┘      └──────┬───────┘      └─────────────┘
                             │
                ┌────────────┼────────────┐
                ▼            ▼            ▼
          ┌─────────┐  ┌──────────┐  ┌──────────┐
          │  Redis   │  │  Celery  │  │  Celery  │
          │ (broker) │  │  Worker  │  │   Beat   │
          └─────────┘  └──────────┘  └──────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
          ┌───────────┐            ┌──────────────┐
          │ YooKassa  │            │  CDEK API 2.0 │
          │  (оплата) │            │  (доставка)   │
          └───────────┘            └──────────────┘
```

**Почему так:**
- **FastAPI + SQLAlchemy 2.0 async** — высокая производительность под нагрузкой, неблокирующий I/O для платежных вебхуков и запросов к внешним API.
- **Celery + Redis** — фоновая обработка статусов доставки/завершения заказов без блокировки HTTP-запросов.
- **Абстрактные классы платежей/доставки** (`BasePaymentGateway`, `BaseDeliveryGateway`) — лёгкое добавление CloudPayments/Boxberry без переписывания бизнес-логики.
- **Settings в БД, а не в `.env`** — администратор меняет комиссии, реферальные бонусы и пр. без передеплоя.
- **Zustand вместо Redux** — минимум бойлерплейта для авторизации и корзины.

---

## 📁 Структура проекта

```
marketplace/
├── docker-compose.yml          # Оркестрация всех сервисов
├── .env.example                 # Переменные окружения
├── backend/
│   ├── app/
│   │   ├── main.py               # Точка входа FastAPI
│   │   ├── core/
│   │   │   ├── config.py         # Настройки (pydantic-settings)
│   │   │   ├── database.py       # Async SQLAlchemy engine
│   │   │   └── security.py       # JWT, bcrypt
│   │   ├── models/models.py      # Все ORM-модели (18 таблиц)
│   │   ├── schemas/schemas.py    # Pydantic v2 схемы
│   │   ├── services/
│   │   │   ├── commission_service.py   # Расчёт комиссии
│   │   │   ├── referral_service.py     # Реферальная логика
│   │   │   ├── payment_service.py      # YooKassa + абстракция
│   │   │   ├── delivery_service.py     # CDEK + абстракция
│   │   │   └── settings_service.py     # Settings из БД
│   │   ├── api/v1/endpoints/
│   │   │   ├── auth.py, products.py, orders.py,
│   │   │   ├── shops.py, cart.py, reviews.py,
│   │   │   ├── admin.py, misc.py (favorites/reports/delivery/categories/users)
│   │   ├── tasks/                # Celery: автозавершение заказов
│   │   └── api/v1/deps.py        # JWT-зависимости/роли
│   ├── alembic/                  # Миграции (начальная — все 18 таблиц)
│   ├── scripts/seed.py           # Создание супер-админа + дефолтные настройки
│   ├── requirements.txt
│   └── Dockerfile
└── frontend/
    ├── src/
    │   ├── api/                  # Axios client + все API-функции
    │   ├── store/                 # Zustand: auth, cart
    │   ├── components/layout/    # MainLayout, AdminLayout
    │   ├── pages/
    │   │   ├── auth/ catalog/ buyer/ seller/ admin/
    │   └── types/
    ├── package.json
    ├── vite.config.ts
    ├── nginx.conf
    └── Dockerfile
```

---

## 🚀 Быстрый старт

### 1. Клонирование репозитория

```bash
git clone <your-repo-url> marketplace
cd marketplace
```

### 2. Настройка переменных окружения

```bash
cp .env.example .env
```

Откройте `.env` и заполните как минимум:

```ini
SECRET_KEY=сгенерируйте-длинную-случайную-строку-минимум-32-символа
YOOKASSA_SHOP_ID=ваш_shop_id_из_личного_кабинета_юкассы
YOOKASSA_SECRET_KEY=ваш_секретный_ключ_юкассы
CDEK_CLIENT_ID=ваш_client_id_сдэк
CDEK_CLIENT_SECRET=ваш_client_secret_сдэк
```

> **Важно:** Если ключи YooKassa/CDEK не заполнены — система продолжит работать:
> доставка рассчитывается по встроенной mock-формуле (200₽ + 100₽/кг),
> а платежи создаются с пустым `confirmation_url` (для тестирования бизнес-логики
> без реальных интеграций). Для продакшена ключи обязательны.

### 3. Запуск через Docker Compose

```bash
docker-compose up -d --build
```

Это поднимет 6 контейнеров:
| Контейнер | Назначение | Порт |
|---|---|---|
| `marketplace_db` | MySQL 8.0 | 3306 |
| `marketplace_redis` | Redis (брокер Celery) | 6379 |
| `marketplace_backend` | FastAPI + Uvicorn | 8000 |
| `marketplace_celery_worker` | Обработка фоновых задач | — |
| `marketplace_celery_beat` | Планировщик (автозавершение заказов) | — |
| `marketplace_frontend` | React (nginx) | 3000 |

### 4. Применение миграций

Миграции и сидинг **выполняются автоматически** при старте backend-контейнера
(см. команду в `docker-compose.yml`):

```bash
alembic upgrade head && python scripts/seed.py && uvicorn app.main:app ...
```

Если нужно прогнать вручную:

```bash
docker exec -it marketplace_backend alembic upgrade head
docker exec -it marketplace_backend python scripts/seed.py
```

### 5. Создание супер-администратора

Скрипт `seed.py` уже создаёт супер-админа автоматически из переменных `.env`:

```ini
FIRST_SUPERUSER_EMAIL=admin@marketplace.com
FIRST_SUPERUSER_PASSWORD=admin123
```

**Обязательно смените пароль после первого входа в продакшене.**

### 6. Доступ к приложению

| Что | Адрес |
|---|---|
| 🛍️ Витрина (фронтенд) | http://localhost:3000 |
| 🔧 Backend API + Swagger | http://localhost:8000/api/v1/docs |
| 👑 Админ-панель | http://localhost:3000/admin |
| ❤️ Health-check | http://localhost:8000/health |

Войдите в админку с `admin@marketplace.com` / `admin123`.

---

## 🧪 Тестирование основных сценариев

### Сценарий 1: Покупатель совершает покупку
1. Зайдите на http://localhost:3000/register, создайте аккаунт с ролью «Покупатель».
2. Перейдите в «Каталог» → добавьте товар в корзину (товары появятся после того, как
   продавец создаст их и они будут одобрены модератором, см. сценарий 2).
3. В корзине нажмите «Оформить заказ», укажите город и адрес.
4. Система рассчитает доставку через CDEK (или mock-формулу) и создаст платёж в YooKassa.
5. Без реальных ключей YooKassa вебхук не придёт автоматически — статус заказа можно
   изменить вручную через админку (`/admin/orders`) для тестирования жизненного цикла.

### Сценарий 2: Продавец публикует товар
1. Зарегистрируйтесь с ролью «Продавец» (или смените роль через `/admin/users`).
2. В `/seller` создайте магазин.
3. В `/seller/products` добавьте товар — он получит статус `pending` (если включена
   премодерация — `enable_premoderation=true` в настройках, по умолчанию включена).
4. Войдите как админ → `/admin/products` → отфильтруйте по «На модерации» → одобрите.
5. Товар появится в каталоге.

### Сценарий 3: Реферальная программа
1. В личном кабинете (`/referral`) скопируйте реферальную ссылку.
2. Зарегистрируйте второго пользователя по этой ссылке (`?ref=КОД` подставится
   автоматически в форму регистрации).
3. Новый пользователь совершает заказ на сумму ≥ `referral_buyer_min_order_amount`
   (по умолчанию 1000₽) и доводит его до статуса `completed`.
4. Пригласивший получает бонусные баллы — проверьте баланс в `/profile`.

### Сценарий 4: Управление комиссией
1. В `/admin/shops` найдите магазин и впишите индивидуальный процент комиссии прямо
   в таблице (inline-редактирование).
2. Либо измените глобальную комиссию в `/admin/settings` → вкладка «Комиссии и платформа».
3. Создайте новый заказ из этого магазина — `commission_percent_used` в заказе будет
   рассчитан по новым правилам автоматически.

### Сценарий 5: Жалобы и модерация
1. Любой авторизованный пользователь может отправить жалобу через API `POST /api/v1/reports`
   (форма в UI каталога товара/магазина).
2. Модератор видит жалобу в `/admin/reports`, рассматривает и проставляет резолюцию.

---

## 🔐 Роли и доступы

| Роль | Доступ |
|---|---|
| `buyer` | каталог, корзина, заказы, отзывы, избранное, рефералка |
| `seller` | + создание магазина, товаров, управление своими заказами |
| `moderator` | `/admin` без финансовых настроек и реферальной программы |
| `superadmin` | полный доступ, включая настройки, комиссии, назначение модераторов |

---

## ⚙️ Все настраиваемые параметры (таблица `settings`)

Редактируются через `/admin/settings` без передеплоя:

| Ключ | Описание | По умолчанию |
|---|---|---|
| `global_commission_percent` | Глобальная комиссия платформы | 10.0% |
| `enable_premoderation` | Премодерация товаров | true |
| `referral_buyer_bonus_amount` | Бонус за покупателя | 100 ₽ |
| `referral_buyer_min_order_amount` | Мин. сумма для бонуса | 1000 ₽ |
| `referral_seller_bonus_amount` | Бонус за продавца | 500 ₽ |
| `referral_bonus_max_discount_percent` | Макс. % оплаты бонусами | 30% |
| `order_auto_delivered_days` | Дней до автоотметки «доставлен» | 14 |
| `order_auto_complete_days` | Дней до автозавершения заказа | 7 |
| `yookassa_shop_id` / `yookassa_secret_key` | Реквизиты YooKassa | — |
| `cdek_client_id` / `cdek_client_secret` | Реквизиты CDEK | — |

---

## 🛠️ Локальная разработка без Docker

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env  # настройте DATABASE_URL на localhost
alembic upgrade head
python scripts/seed.py
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

## 📦 Остановка и очистка

```bash
docker-compose down              # остановить контейнеры
docker-compose down -v           # + удалить volumes (БД, аплоады)
```

---

## 🧩 Расширение интеграций

Для добавления **CloudPayments**: реализуйте методы в
`backend/app/services/payment_service.py` → класс `CloudPaymentsGateway`
(структура уже заложена, наследует `BasePaymentGateway`).

Для **Boxberry**: аналогично в `backend/app/services/delivery_service.py` →
класс `BoxberryGateway` (наследует `BaseDeliveryGateway`).

Переключение реализуется в factory-функциях `get_payment_gateway()` /
`get_delivery_gateway()` — смените возвращаемый класс по флагу в `settings`.
