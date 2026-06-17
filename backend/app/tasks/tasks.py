"""
Background tasks: auto order status progression.
"""
import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.models import DeliveryInfo, Order, OrderStatus
from app.tasks.celery_app import celery_app


async def _auto_mark_delivered_async():
    from app.services.settings_service import get_setting
    async with AsyncSessionLocal() as db:
        days_str = await get_setting(db, "order_auto_delivered_days")
        days = int(days_str)
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        result = await db.execute(
            select(Order)
            .join(Order.delivery_info)
            .where(
                Order.status == OrderStatus.shipped,
                DeliveryInfo.shipped_at <= cutoff,
            )
        )
        orders = result.scalars().all()
        for order in orders:
            order.status = OrderStatus.delivered
            if order.delivery_info:
                order.delivery_info.delivered_at = datetime.now(timezone.utc)

        await db.commit()
        return len(orders)


async def _auto_complete_orders_async():
    from app.services.settings_service import get_setting
    from app.services.referral_service import process_buyer_referral_reward, process_seller_referral_reward
    from app.models.models import OrderItem, Product, Shop, User, Transaction, TransactionType

    async with AsyncSessionLocal() as db:
        days_str = await get_setting(db, "order_auto_complete_days")
        days = int(days_str)
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        result = await db.execute(
            select(Order)
            .join(Order.delivery_info)
            .where(
                Order.status == OrderStatus.delivered,
                DeliveryInfo.delivered_at <= cutoff,
            )
        )
        orders = result.scalars().all()
        for order in orders:
            order.status = OrderStatus.completed

            # Credit seller
            items_res = await db.execute(
                select(OrderItem).where(OrderItem.order_id == order.id)
            )
            items = items_res.scalars().all()
            if items:
                prod_res = await db.execute(select(Product).where(Product.id == items[0].product_id))
                product = prod_res.scalar_one_or_none()
                if product:
                    shop_res = await db.execute(select(Shop).where(Shop.id == product.shop_id))
                    shop = shop_res.scalar_one_or_none()
                    if shop:
                        owner_res = await db.execute(select(User).where(User.id == shop.owner_id))
                        owner = owner_res.scalar_one_or_none()
                        if owner:
                            owner.balance += order.seller_net
                            tx = Transaction(
                                user_id=owner.id,
                                type=TransactionType.order_payment,
                                amount=order.seller_net,
                                order_id=order.id,
                                description=f"Автовыплата за заказ #{order.id}",
                                balance_after=owner.balance,
                            )
                            db.add(tx)
                            shop.total_sales += 1

            await process_buyer_referral_reward(order, db)
            await process_seller_referral_reward(order, db)

        await db.commit()
        return len(orders)


@celery_app.task(name="app.tasks.tasks.auto_mark_delivered")
def auto_mark_delivered():
    """Mark shipped orders as delivered after configured number of days."""
    return asyncio.get_event_loop().run_until_complete(_auto_mark_delivered_async())


@celery_app.task(name="app.tasks.tasks.auto_complete_orders")
def auto_complete_orders():
    """Auto-complete delivered orders after configured number of days."""
    return asyncio.get_event_loop().run_until_complete(_auto_complete_orders_async())
