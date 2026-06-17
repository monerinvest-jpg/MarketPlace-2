"""
Orders: creation, status updates, payment initiation, webhook handling.
"""
import json
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import get_current_seller, get_current_user
from app.core.database import get_db
from app.models.models import (
    CartItem, Coupon, DeliveryInfo, Order, OrderItem, OrderStatus,
    Payment, PaymentGateway, PaymentStatus, Product, ProductStatus,
    Shop, Transaction, TransactionType, User, BalanceTransaction, BalanceTransactionType,
)
from app.schemas.schemas import OrderCreate, OrderOut, OrderStatusUpdate
from app.services.commission_service import calculate_order_financials, get_effective_commission
from app.services.delivery_service import get_delivery_gateway
from app.services.payment_service import get_payment_gateway
from app.services.referral_service import process_buyer_referral_reward, process_seller_referral_reward
from app.services.settings_service import get_referral_settings

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create order from cart. Calculates delivery, applies coupon/bonus,
    computes commission, creates YooKassa payment.
    """
    # 1. Load cart
    cart_result = await db.execute(
        select(CartItem)
        .options(selectinload(CartItem.product).selectinload(Product.shop))
        .where(CartItem.user_id == current_user.id)
    )
    cart_items = cart_result.scalars().all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    # 2. Validate products and compute subtotal
    subtotal = Decimal("0")
    order_items_data = []
    shops = {}
    for item in cart_items:
        product = item.product
        if product.status != ProductStatus.active:
            raise HTTPException(status_code=400, detail=f"Product '{product.title}' is not available")
        if product.quantity < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough stock for '{product.title}': requested {item.quantity}, available {product.quantity}",
            )
        line_total = product.price * item.quantity
        subtotal += line_total
        order_items_data.append({
            "product": product,
            "quantity": item.quantity,
            "price_at_time": product.price,
        })
        shops[product.shop_id] = product.shop

    # 3. Get commission (use first shop's commission; for multi-shop orders use global)
    first_shop = list(shops.values())[0]
    commission_percent = await get_effective_commission(db, first_shop)

    # 4. Calculate delivery cost
    delivery_gw = get_delivery_gateway()
    total_weight = sum(
        item["product"].weight_g * item["quantity"] for item in order_items_data
    )
    rate = await delivery_gw.calculate_rate("Москва", payload.city_to, total_weight)
    delivery_cost = rate.cost

    # 5. Validate and apply coupon
    coupon_discount = Decimal("0")
    coupon_obj = None
    if payload.coupon_code:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        coupon_result = await db.execute(
            select(Coupon).where(
                Coupon.code == payload.coupon_code,
                Coupon.is_active == True,
                Coupon.valid_from <= now,
                Coupon.valid_until >= now,
            )
        )
        coupon_obj = coupon_result.scalar_one_or_none()
        if not coupon_obj:
            raise HTTPException(status_code=400, detail="Invalid or expired coupon code")
        if coupon_obj.max_uses > 0 and coupon_obj.used_count >= coupon_obj.max_uses:
            raise HTTPException(status_code=400, detail="Coupon usage limit reached")
        if subtotal < coupon_obj.min_order_amount:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum order amount for this coupon is {coupon_obj.min_order_amount} ₽",
            )
        if coupon_obj.discount_type.value == "percent":
            coupon_discount = (subtotal * coupon_obj.discount_value / 100).quantize(Decimal("0.01"))
        else:
            coupon_discount = min(coupon_obj.discount_value, subtotal)
        coupon_obj.used_count += 1

    # 6. Validate and apply bonus
    ref_settings = await get_referral_settings(db)
    max_bonus_pct = ref_settings["referral_bonus_max_discount_percent"]
    max_bonus_allowed = (subtotal * max_bonus_pct / 100).quantize(Decimal("0.01"))
    bonus_to_use = min(payload.bonus_to_use, max_bonus_allowed, current_user.bonus_balance)

    # 7. Final financials
    financials = calculate_order_financials(
        subtotal=subtotal,
        delivery_cost=delivery_cost,
        commission_percent=commission_percent,
        bonus_used=bonus_to_use,
        coupon_discount=coupon_discount,
    )

    # 8. Create order
    order = Order(
        buyer_id=current_user.id,
        total_price=financials["total_price"],
        subtotal=subtotal,
        delivery_cost=delivery_cost,
        platform_fee=financials["platform_fee"],
        seller_net=financials["seller_net"],
        commission_percent_used=financials["commission_percent_used"],
        bonus_used=bonus_to_use,
        coupon_discount=coupon_discount,
        status=OrderStatus.pending_payment,
        delivery_address=payload.delivery_address,
        coupon_id=coupon_obj.id if coupon_obj else None,
    )
    db.add(order)
    await db.flush()

    # 9. Create order items and reserve stock
    for item_data in order_items_data:
        oi = OrderItem(
            order_id=order.id,
            product_id=item_data["product"].id,
            quantity=item_data["quantity"],
            price_at_time=item_data["price_at_time"],
        )
        db.add(oi)
        item_data["product"].quantity -= item_data["quantity"]

    # 10. Create delivery info
    delivery = DeliveryInfo(
        order_id=order.id,
        delivery_service=rate.service,
        cost=delivery_cost,
        estimated_days=rate.estimated_days,
        city_from="Москва",
        city_to=payload.city_to,
        address=payload.delivery_address,
    )
    db.add(delivery)

    # 11. Deduct bonus from buyer
    if bonus_to_use > 0:
        current_user.bonus_balance -= bonus_to_use
        bal_tx = BalanceTransaction(
            user_id=current_user.id,
            change=-bonus_to_use,
            type=BalanceTransactionType.debit,
            reference_type="order",
            reference_id=order.id,
            description=f"Оплата бонусами по заказу #{order.id}",
            balance_after=current_user.bonus_balance,
        )
        db.add(bal_tx)

    # 12. Clear cart
    for item in cart_items:
        await db.delete(item)

    await db.flush()

    # 13. Create YooKassa payment
    try:
        payment_gw = get_payment_gateway()
        result = await payment_gw.create_payment(
            order_id=order.id,
            amount=financials["total_price"],
            description=f"Заказ #{order.id} на маркетплейсе",
            return_url=None,
        )
        payment = Payment(
            order_id=order.id,
            gateway=PaymentGateway.yookassa,
            gateway_payment_id=result.gateway_payment_id,
            amount=financials["total_price"],
            status=PaymentStatus.pending,
            confirmation_url=result.confirmation_url,
        )
    except Exception:
        # If payment gateway fails, create pending payment without URL
        payment = Payment(
            order_id=order.id,
            gateway=PaymentGateway.yookassa,
            amount=financials["total_price"],
            status=PaymentStatus.pending,
        )
    db.add(payment)

    await db.commit()
    await db.refresh(order)

    # Reload with relationships
    result_obj = await db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.payment),
            selectinload(Order.delivery_info),
        )
        .where(Order.id == order.id)
    )
    return result_obj.scalar_one()


@router.get("", response_model=dict)
async def list_my_orders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    query = (
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.payment),
            selectinload(Order.delivery_info),
        )
        .where(Order.buyer_id == current_user.id)
        .order_by(Order.created_at.desc())
    )
    total_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = total_result.scalar_one()
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    orders = result.scalars().all()
    return {
        "items": [OrderOut.model_validate(o) for o in orders],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.payment),
            selectinload(Order.delivery_info),
        )
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Access check: buyer or seller of the products
    if order.buyer_id != current_user.id:
        # Check if current user is the seller
        shop_result = await db.execute(select(Shop).where(Shop.owner_id == current_user.id))
        shop = shop_result.scalar_one_or_none()
        if not shop:
            raise HTTPException(status_code=403, detail="Access denied")
        product_ids = [item.product_id for item in order.items]
        seller_products = await db.execute(
            select(Product.id).where(Product.id.in_(product_ids), Product.shop_id == shop.id)
        )
        if not seller_products.scalars().all():
            raise HTTPException(status_code=403, detail="Access denied")

    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
async def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Seller can update status to shipped. Buyer can cancel."""
    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product).selectinload(Product.images),
            selectinload(Order.payment),
            selectinload(Order.delivery_info),
        )
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Authorization
    is_buyer = order.buyer_id == current_user.id
    shop_result = await db.execute(select(Shop).where(Shop.owner_id == current_user.id))
    shop = shop_result.scalar_one_or_none()
    is_seller = bool(shop)

    allowed_transitions = {
        OrderStatus.paid: [OrderStatus.processing, OrderStatus.cancelled],
        OrderStatus.processing: [OrderStatus.shipped],
        OrderStatus.shipped: [OrderStatus.delivered],
        OrderStatus.delivered: [OrderStatus.completed],
        OrderStatus.pending_payment: [OrderStatus.cancelled],
    }

    if payload.status not in allowed_transitions.get(order.status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from {order.status} to {payload.status}",
        )

    if payload.status in (OrderStatus.shipped,) and not is_seller:
        raise HTTPException(status_code=403, detail="Only seller can mark order as shipped")
    if payload.status == OrderStatus.cancelled and not (is_buyer or is_seller):
        raise HTTPException(status_code=403, detail="Access denied")

    order.status = payload.status

    if payload.tracking_number and order.delivery_info:
        from datetime import datetime, timezone
        order.delivery_info.tracking_number = payload.tracking_number
        order.delivery_info.shipped_at = datetime.now(timezone.utc)

    # On completion: credit seller
    if payload.status == OrderStatus.completed:
        seller_shop_result = await db.execute(
            select(Shop).join(Shop.products).where(
                Shop.products.any(id=order.items[0].product_id)
            )
        )
        # Simple: credit to shop owner
        from app.models.models import Product as P
        prod_res = await db.execute(select(P).where(P.id == order.items[0].product_id))
        prod = prod_res.scalar_one_or_none()
        if prod:
            shop_res = await db.execute(select(Shop).where(Shop.id == prod.shop_id))
            s = shop_res.scalar_one_or_none()
            if s:
                owner_res = await db.execute(select(User).where(User.id == s.owner_id))
                owner = owner_res.scalar_one_or_none()
                if owner:
                    owner.balance += order.seller_net
                    tx = Transaction(
                        user_id=owner.id,
                        type=TransactionType.order_payment,
                        amount=order.seller_net,
                        order_id=order.id,
                        description=f"Выплата за заказ #{order.id}",
                        balance_after=owner.balance,
                    )
                    db.add(tx)
                    s.total_sales += 1

        # Process referral rewards
        await process_buyer_referral_reward(order, db)
        await process_seller_referral_reward(order, db)

    # On refund: return money via gateway
    if payload.status == OrderStatus.cancelled and order.status == OrderStatus.paid:
        if order.payment and order.payment.gateway_payment_id:
            try:
                gw = get_payment_gateway()
                await gw.refund_payment(order.payment.gateway_payment_id, order.total_price)
                order.payment.status = PaymentStatus.refunded
            except Exception:
                pass  # Log in production
        # Restore stock
        for item in order.items:
            item.product.quantity += item.quantity
        # Return bonus
        if order.bonus_used > 0:
            buyer_res = await db.execute(select(User).where(User.id == order.buyer_id))
            buyer = buyer_res.scalar_one_or_none()
            if buyer:
                buyer.bonus_balance += order.bonus_used

    await db.commit()
    await db.refresh(order)
    return order


@router.post("/webhook/yookassa")
async def yookassa_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle YooKassa payment notifications."""
    body = await request.body()

    gw = get_payment_gateway()
    if not gw.verify_webhook(body, dict(request.headers)):
        raise HTTPException(status_code=400, detail="Invalid webhook")

    try:
        data = json.loads(body)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    if data.get("type") != "notification":
        return {"status": "ignored"}

    obj = data.get("object", {})
    gateway_payment_id = obj.get("id")
    yoo_status = obj.get("status")

    if not gateway_payment_id:
        return {"status": "ignored"}

    result = await db.execute(
        select(Payment).where(Payment.gateway_payment_id == gateway_payment_id)
    )
    payment = result.scalar_one_or_none()
    if not payment:
        return {"status": "not_found"}

    order_result = await db.execute(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .where(Order.id == payment.order_id)
    )
    order = order_result.scalar_one_or_none()
    if not order:
        return {"status": "order_not_found"}

    if yoo_status == "succeeded":
        from datetime import datetime, timezone
        payment.status = PaymentStatus.succeeded
        payment.paid_at = datetime.now(timezone.utc)
        order.status = OrderStatus.paid
    elif yoo_status in ("cancelled", "refunded"):
        payment.status = PaymentStatus.cancelled
        order.status = OrderStatus.cancelled
        # Restore stock
        for item in order.items:
            item.product.quantity += item.quantity

    await db.commit()
    return {"status": "ok"}
