"""
Admin API endpoints. All require moderator or superadmin role.
"""
from decimal import Decimal
from typing import Optional
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import get_current_moderator_or_admin, get_current_superadmin
from app.core.database import get_db
from app.core.security import get_password_hash
from app.models.models import (
    BalanceTransaction, BalanceTransactionType, Coupon, Order, OrderItem, OrderStatus,
    Payment, PaymentStatus, Product, ProductStatus, Referral, Report, ReportStatus,
    Shop, Transaction, TransactionType, User, UserRole, Category, Setting,
)
from app.schemas.schemas import (
    BulkSettingsUpdate, CouponCreate, CouponOut, DashboardStats,
    OrderOut, OrderStatusUpdate, ProductModerationUpdate, ProductOut,
    ReportOut, ReportUpdate, SettingOut, SettingUpdate,
    ShopAdminUpdate, ShopOut, UserAdminUpdate, UserOut, CategoryCreate, CategoryOut, CategoryUpdate,
)
from app.services.settings_service import get_all_settings, set_setting

router = APIRouter(prefix="/admin", tags=["admin"])

# ─── Dashboard ────────────────────────────────────────────────────────────────

@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    total_orders = (await db.execute(select(func.count(Order.id)))).scalar_one()
    orders_today = (await db.execute(
        select(func.count(Order.id)).where(Order.created_at >= today_start)
    )).scalar_one()

    revenue_row = await db.execute(
        select(func.coalesce(func.sum(Order.total_price), 0))
        .where(Order.status.in_([OrderStatus.paid, OrderStatus.completed, OrderStatus.shipped, OrderStatus.delivered]))
    )
    total_revenue = Decimal(str(revenue_row.scalar_one()))

    revenue_today_row = await db.execute(
        select(func.coalesce(func.sum(Order.total_price), 0))
        .where(
            Order.status.in_([OrderStatus.paid, OrderStatus.completed, OrderStatus.shipped, OrderStatus.delivered]),
            Order.created_at >= today_start,
        )
    )
    revenue_today = Decimal(str(revenue_today_row.scalar_one()))

    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    new_users_today = (await db.execute(
        select(func.count(User.id)).where(User.created_at >= today_start)
    )).scalar_one()

    total_products = (await db.execute(select(func.count(Product.id)))).scalar_one()
    pending_mod = (await db.execute(
        select(func.count(Product.id)).where(Product.status == ProductStatus.pending)
    )).scalar_one()

    open_reports = (await db.execute(
        select(func.count()).where(Report.status == ReportStatus.open)
    )).scalar_one()

    return DashboardStats(
        total_orders=total_orders,
        orders_today=orders_today,
        total_revenue=total_revenue,
        revenue_today=revenue_today,
        total_users=total_users,
        new_users_today=new_users_today,
        total_products=total_products,
        pending_moderation=pending_mod,
        open_reports=open_reports,
    )


# ─── Users ────────────────────────────────────────────────────────────────────

@router.get("/users", response_model=dict)
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
):
    query = select(User)
    if q:
        query = query.where(
            User.email.ilike(f"%{q}%") | User.full_name.ilike(f"%{q}%")
        )
    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    users = result.scalars().all()
    return {"items": [UserOut.model_validate(u) for u in users], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.patch("/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: int,
    payload: UserAdminUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Only superadmin can change roles
    if payload.role is not None and current_user.role != UserRole.superadmin:
        raise HTTPException(status_code=403, detail="Only superadmin can change roles")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user


# ─── Shops ────────────────────────────────────────────────────────────────────

@router.get("/shops", response_model=dict)
async def list_shops(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: Optional[str] = None,
    is_active: Optional[bool] = None,
):
    query = select(Shop)
    if q:
        query = query.where(Shop.name.ilike(f"%{q}%"))
    if is_active is not None:
        query = query.where(Shop.is_active == is_active)
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(Shop.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    shops = result.scalars().all()
    return {"items": [ShopOut.model_validate(s) for s in shops], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.patch("/shops/{shop_id}", response_model=ShopOut)
async def update_shop(
    shop_id: int,
    payload: ShopAdminUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(Shop).where(Shop.id == shop_id))
    shop = result.scalar_one_or_none()
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(shop, field, value)
    await db.commit()
    await db.refresh(shop)
    return shop


# ─── Products (moderation) ────────────────────────────────────────────────────

@router.get("/products", response_model=dict)
async def list_products_admin(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = None,
):
    query = select(Product).options(selectinload(Product.images))
    if status_filter:
        query = query.where(Product.status == status_filter)
    if q:
        query = query.where(Product.title.ilike(f"%{q}%"))
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(Product.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    products = result.scalars().all()
    return {"items": [ProductOut.model_validate(p) for p in products], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.patch("/products/{product_id}/moderate", response_model=ProductOut)
async def moderate_product(
    product_id: int,
    payload: ProductModerationUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(Product).options(selectinload(Product.images)).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if payload.status == ProductStatus.rejected and not payload.moderation_reason:
        raise HTTPException(status_code=400, detail="Rejection reason is required")
    product.status = payload.status
    product.moderation_reason = payload.moderation_reason
    await db.commit()
    await db.refresh(product)
    return product


@router.post("/products/bulk-moderate")
async def bulk_moderate(
    product_ids: list[int],
    new_status: ProductStatus,
    reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    if new_status == ProductStatus.rejected and not reason:
        raise HTTPException(status_code=400, detail="Rejection reason required")
    await db.execute(
        update(Product)
        .where(Product.id.in_(product_ids))
        .values(status=new_status, moderation_reason=reason)
    )
    await db.commit()
    return {"updated": len(product_ids)}


# ─── Orders ───────────────────────────────────────────────────────────────────

@router.get("/orders", response_model=dict)
async def list_orders_admin(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = None,
):
    query = select(Order).options(
        selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
        selectinload(Order.payment),
        selectinload(Order.delivery_info),
    )
    if status_filter:
        query = query.where(Order.status == status_filter)
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(Order.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    orders = result.scalars().all()
    return {"items": [OrderOut.model_validate(o) for o in orders], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
async def update_order_admin(
    order_id: int,
    payload: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images), selectinload(Order.payment), selectinload(Order.delivery_info))
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.status = payload.status
    if payload.tracking_number and order.delivery_info:
        order.delivery_info.tracking_number = payload.tracking_number
    await db.commit()
    await db.refresh(order)
    return order


@router.post("/orders/{order_id}/refund")
async def initiate_refund(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(Order).options(selectinload(Order.payment)).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not order.payment or not order.payment.gateway_payment_id:
        raise HTTPException(status_code=400, detail="No payment to refund")

    from app.services.payment_service import get_payment_gateway
    gw = get_payment_gateway()
    success = await gw.refund_payment(order.payment.gateway_payment_id, order.total_price)
    if success:
        order.status = OrderStatus.refunded
        order.payment.status = PaymentStatus.refunded
        await db.commit()
        return {"status": "refunded"}
    raise HTTPException(status_code=502, detail="Refund failed at payment gateway")


# ─── Categories ───────────────────────────────────────────────────────────────

@router.get("/categories", response_model=list[CategoryOut])
async def list_categories_admin(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(
        select(Category).options(selectinload(Category.children)).where(Category.parent_id == None)
    )
    return result.scalars().all()


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(
    payload: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    cat = Category(**payload.model_dump())
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat


@router.put("/categories/{cat_id}", response_model=CategoryOut)
async def update_category(
    cat_id: int,
    payload: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(select(Category).where(Category.id == cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(cat, field, value)
    await db.commit()
    await db.refresh(cat)
    return cat


@router.delete("/categories/{cat_id}", status_code=204)
async def delete_category(
    cat_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(select(Category).where(Category.id == cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    await db.delete(cat)
    await db.commit()


# ─── Reports ──────────────────────────────────────────────────────────────────

@router.get("/reports", response_model=dict)
async def list_reports(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
):
    query = select(Report)
    if status_filter:
        query = query.where(Report.status == status_filter)
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(Report.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    reports = result.scalars().all()
    return {"items": [ReportOut.model_validate(r) for r in reports], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.patch("/reports/{report_id}", response_model=ReportOut)
async def update_report(
    report_id: int,
    payload: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(report, field, value)
    await db.commit()
    await db.refresh(report)
    return report


# ─── Settings ─────────────────────────────────────────────────────────────────

@router.get("/settings", response_model=list[SettingOut])
async def get_settings(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    settings_map = await get_all_settings(db)
    await db.commit()
    return list(settings_map.values())


@router.patch("/settings/{key}", response_model=SettingOut)
async def update_setting(
    key: str,
    payload: SettingUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    setting = await set_setting(db, key, payload.value)
    await db.commit()
    await db.refresh(setting)
    return setting


@router.patch("/settings", response_model=list[SettingOut])
async def bulk_update_settings(
    payload: BulkSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    results = []
    for key, value in payload.settings.items():
        s = await set_setting(db, key, value)
        results.append(s)
    await db.commit()
    return results


# ─── Coupons ──────────────────────────────────────────────────────────────────

@router.get("/coupons", response_model=list[CouponOut])
async def list_coupons(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
):
    result = await db.execute(select(Coupon).order_by(Coupon.created_at.desc()))
    return result.scalars().all()


@router.post("/coupons", response_model=CouponOut, status_code=201)
async def create_coupon(
    payload: CouponCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    from sqlalchemy.exc import IntegrityError
    coupon = Coupon(**payload.model_dump())
    db.add(coupon)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Coupon code already exists")
    await db.refresh(coupon)
    return coupon


@router.delete("/coupons/{coupon_id}", status_code=204)
async def delete_coupon(
    coupon_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = result.scalar_one_or_none()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    await db.delete(coupon)
    await db.commit()


# ─── Moderators management (superadmin only) ──────────────────────────────────

@router.get("/moderators", response_model=list[UserOut])
async def list_moderators(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(
        select(User).where(User.role == UserRole.moderator)
    )
    return result.scalars().all()


@router.post("/moderators/{user_id}/assign", response_model=UserOut)
async def assign_moderator(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = UserRole.moderator
    user.is_staff = True
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/moderators/{user_id}/remove", response_model=UserOut)
async def remove_moderator(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = UserRole.buyer
    user.is_staff = False
    await db.commit()
    await db.refresh(user)
    return user


# ─── Referrals ────────────────────────────────────────────────────────────────

@router.get("/referrals", response_model=dict)
async def list_referrals(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_moderator_or_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    query = select(Referral)
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.order_by(Referral.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    referrals = result.scalars().all()
    from app.schemas.schemas import ReferralOut
    return {"items": [ReferralOut.model_validate(r) for r in referrals], "total": total, "page": page, "page_size": page_size, "pages": max(1, -(-total // page_size))}


@router.post("/referrals/manual-bonus")
async def manual_bonus(
    user_id: int,
    amount: Decimal,
    is_cash: bool = False,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_superadmin),
):
    """Manually credit bonus or cash to a user."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if is_cash:
        user.balance += amount
    else:
        user.bonus_balance += amount

    bal_tx = BalanceTransaction(
        user_id=user.id,
        change=amount,
        type=BalanceTransactionType.credit,
        reference_type="manual",
        description="Ручное начисление администратором",
        balance_after=user.balance if is_cash else user.bonus_balance,
    )
    db.add(bal_tx)
    await db.commit()
    return {"status": "credited", "amount": amount}
