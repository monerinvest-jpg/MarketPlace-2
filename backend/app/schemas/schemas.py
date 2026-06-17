"""
Pydantic v2 schemas for request/response validation.
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.models import (
    BalanceTransactionType, DiscountType, OrderStatus, PaymentGateway,
    PaymentStatus, ProductStatus, ReferralType, ReportStatus,
    TransactionType, UserRole,
)


# ─────────────────────────────────────────────
# Base
# ─────────────────────────────────────────────

class OrmBase(BaseModel):
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ─────────────────────────────────────────────
# User
# ─────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str = Field(min_length=2)
    phone: Optional[str] = None
    role: UserRole = UserRole.buyer
    referral_code: Optional[str] = None  # code of the referrer


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)


class UserAdminUpdate(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[UserRole] = None
    is_staff: Optional[bool] = None


class UserOut(OrmBase):
    id: int
    email: str
    full_name: str
    phone: Optional[str]
    role: UserRole
    referral_code: Optional[str]
    balance: Decimal
    bonus_balance: Decimal
    is_active: bool
    is_staff: bool
    is_superuser: bool
    created_at: datetime


class UserProfile(OrmBase):
    id: int
    email: str
    full_name: str
    phone: Optional[str]
    role: UserRole
    referral_code: Optional[str]
    balance: Decimal
    bonus_balance: Decimal
    created_at: datetime


# ─────────────────────────────────────────────
# Shop
# ─────────────────────────────────────────────

class ShopCreate(BaseModel):
    name: str = Field(min_length=2)
    description: Optional[str] = None


class ShopUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None


class ShopAdminUpdate(BaseModel):
    is_active: Optional[bool] = None
    commission_percent: Optional[Decimal] = Field(None, ge=0, le=100)


class ShopOut(OrmBase):
    id: int
    owner_id: int
    name: str
    description: Optional[str]
    logo_url: Optional[str]
    commission_percent: Optional[Decimal]
    is_active: bool
    rating: Decimal
    total_sales: int
    created_at: datetime


# ─────────────────────────────────────────────
# Category
# ─────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str
    slug: str
    parent_id: Optional[int] = None
    image: Optional[str] = None
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    parent_id: Optional[int] = None
    image: Optional[str] = None
    sort_order: Optional[int] = None


class CategoryOut(OrmBase):
    id: int
    parent_id: Optional[int]
    name: str
    slug: str
    image: Optional[str]
    sort_order: int
    children: List["CategoryOut"] = []


CategoryOut.model_rebuild()


# ─────────────────────────────────────────────
# Product
# ─────────────────────────────────────────────

class ProductImageOut(OrmBase):
    id: int
    url: str
    is_main: bool
    sort_order: int


class ProductCreate(BaseModel):
    category_id: int
    title: str = Field(min_length=3)
    description: Optional[str] = None
    price: Decimal = Field(gt=0)
    compare_at_price: Optional[Decimal] = None
    quantity: int = Field(ge=0)
    weight_g: int = Field(default=500, ge=1)


class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0)
    compare_at_price: Optional[Decimal] = None
    quantity: Optional[int] = Field(None, ge=0)
    weight_g: Optional[int] = None


class ProductModerationUpdate(BaseModel):
    status: ProductStatus
    moderation_reason: Optional[str] = None


class ProductOut(OrmBase):
    id: int
    shop_id: int
    category_id: int
    title: str
    description: Optional[str]
    price: Decimal
    compare_at_price: Optional[Decimal]
    quantity: int
    weight_g: int
    status: ProductStatus
    moderation_reason: Optional[str]
    rating: Decimal
    reviews_count: int
    views_count: int
    images: List[ProductImageOut] = []
    created_at: datetime


class ProductListOut(OrmBase):
    id: int
    shop_id: int
    category_id: int
    title: str
    price: Decimal
    compare_at_price: Optional[Decimal]
    quantity: int
    status: ProductStatus
    rating: Decimal
    reviews_count: int
    images: List[ProductImageOut] = []


# ─────────────────────────────────────────────
# Cart
# ─────────────────────────────────────────────

class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1)


class CartItemOut(OrmBase):
    id: int
    product_id: int
    quantity: int
    product: ProductListOut


# ─────────────────────────────────────────────
# Order
# ─────────────────────────────────────────────

class OrderItemOut(OrmBase):
    id: int
    product_id: int
    quantity: int
    price_at_time: Decimal
    product: ProductListOut


class DeliveryInfoOut(OrmBase):
    id: int
    delivery_service: str
    tracking_number: Optional[str]
    cost: Decimal
    estimated_days: int
    city_from: str
    city_to: str
    address: str
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]


class OrderCreate(BaseModel):
    delivery_address: str
    city_to: str
    coupon_code: Optional[str] = None
    bonus_to_use: Decimal = Field(default=Decimal("0"), ge=0)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus
    tracking_number: Optional[str] = None


class OrderOut(OrmBase):
    id: int
    buyer_id: int
    total_price: Decimal
    subtotal: Decimal
    delivery_cost: Decimal
    platform_fee: Decimal
    seller_net: Decimal
    commission_percent_used: Decimal
    bonus_used: Decimal
    coupon_discount: Decimal
    status: OrderStatus
    delivery_address: str
    items: List[OrderItemOut] = []
    payment: Optional["PaymentOut"] = None
    delivery_info: Optional[DeliveryInfoOut] = None
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────
# Payment
# ─────────────────────────────────────────────

class PaymentOut(OrmBase):
    id: int
    order_id: int
    gateway: PaymentGateway
    gateway_payment_id: Optional[str]
    amount: Decimal
    status: PaymentStatus
    confirmation_url: Optional[str]
    paid_at: Optional[datetime]


OrderOut.model_rebuild()


# ─────────────────────────────────────────────
# Review
# ─────────────────────────────────────────────

class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: Optional[str] = None


class ReviewOut(OrmBase):
    id: int
    user_id: int
    product_id: int
    rating: int
    text: Optional[str]
    created_at: datetime
    user: UserProfile


# ─────────────────────────────────────────────
# Coupon
# ─────────────────────────────────────────────

class CouponCreate(BaseModel):
    code: str
    discount_type: DiscountType
    discount_value: Decimal = Field(gt=0)
    valid_from: datetime
    valid_until: datetime
    max_uses: int = 0
    min_order_amount: Decimal = Decimal("0.00")
    is_active: bool = True


class CouponOut(OrmBase):
    id: int
    code: str
    discount_type: DiscountType
    discount_value: Decimal
    valid_from: datetime
    valid_until: datetime
    max_uses: int
    used_count: int
    min_order_amount: Decimal
    is_active: bool


class CouponValidateOut(BaseModel):
    valid: bool
    discount: Decimal
    message: str


# ─────────────────────────────────────────────
# Report
# ─────────────────────────────────────────────

class ReportCreate(BaseModel):
    target_type: str = Field(pattern="^(product|shop|user)$")
    target_id: int
    reason: str = Field(min_length=10)


class ReportUpdate(BaseModel):
    status: ReportStatus
    resolution: Optional[str] = None
    moderator_id: Optional[int] = None


class ReportOut(OrmBase):
    id: int
    reporter_id: int
    target_type: str
    target_id: int
    reason: str
    status: ReportStatus
    moderator_id: Optional[int]
    resolution: Optional[str]
    created_at: datetime


# ─────────────────────────────────────────────
# Referral
# ─────────────────────────────────────────────

class ReferralOut(OrmBase):
    id: int
    referrer_id: int
    referred_user_id: int
    type: ReferralType
    code: str
    reward_paid: bool
    created_at: datetime


# ─────────────────────────────────────────────
# Settings
# ─────────────────────────────────────────────

class SettingOut(BaseModel):
    key: str
    value: str
    description: Optional[str]
    updated_at: datetime

    model_config = {"from_attributes": True}


class SettingUpdate(BaseModel):
    value: str


class BulkSettingsUpdate(BaseModel):
    settings: dict[str, str]


# ─────────────────────────────────────────────
# Delivery calculation
# ─────────────────────────────────────────────

class DeliveryCalculateRequest(BaseModel):
    city_from: str = "Москва"
    city_to: str
    weight_g: int = 500


class DeliveryCalculateResponse(BaseModel):
    cost: Decimal
    estimated_days: int
    service: str


# ─────────────────────────────────────────────
# Pagination helper
# ─────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int


# ─────────────────────────────────────────────
# Dashboard stats (admin)
# ─────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_orders: int
    orders_today: int
    total_revenue: Decimal
    revenue_today: Decimal
    total_users: int
    new_users_today: int
    total_products: int
    pending_moderation: int
    open_reports: int


class BalanceTransactionOut(OrmBase):
    id: int
    user_id: int
    change: Decimal
    type: BalanceTransactionType
    reference_type: Optional[str]
    reference_id: Optional[int]
    description: Optional[str]
    balance_after: Decimal
    created_at: datetime
