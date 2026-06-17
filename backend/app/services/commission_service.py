"""
Commission calculation service.
Determines the effective commission rate for an order and
computes platform_fee / seller_net.
"""
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Shop
from app.services.settings_service import get_global_commission


async def get_effective_commission(db: AsyncSession, shop: Shop) -> Decimal:
    """Return the commission % to apply: shop-level if set, else global."""
    if shop.commission_percent is not None:
        return shop.commission_percent
    return await get_global_commission(db)


def calculate_order_financials(
    subtotal: Decimal,
    delivery_cost: Decimal,
    commission_percent: Decimal,
    bonus_used: Decimal = Decimal("0"),
    coupon_discount: Decimal = Decimal("0"),
) -> dict:
    """
    Calculate all financial fields for an order.

    Returns:
        platform_fee      – amount the platform keeps from the subtotal
        seller_net        – amount credited to the seller
        total_price       – amount the buyer pays (subtotal + delivery - bonus - coupon)
        commission_percent_used – the commission rate applied
    """
    platform_fee = (subtotal * commission_percent / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    seller_net = (subtotal - platform_fee).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Discount applied before charging buyer; does not reduce platform fee
    discount = (bonus_used + coupon_discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_price = max(
        (subtotal + delivery_cost - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        Decimal("1.00"),  # minimum 1 ruble to avoid zero-value payments
    )

    return {
        "platform_fee": platform_fee,
        "seller_net": seller_net,
        "total_price": total_price,
        "commission_percent_used": commission_percent,
    }
