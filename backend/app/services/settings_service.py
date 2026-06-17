"""
Settings service: read/write all platform settings from the `settings` table.
Provides typed helpers for common settings like global commission, referral params.
"""
from decimal import Decimal
from typing import Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.models import Setting

# Default values used when a setting is not yet in the DB
DEFAULTS: Dict[str, str] = {
    "global_commission_percent": "10.0",
    "enable_premoderation": "true",
    "referral_buyer_bonus_amount": "100",
    "referral_buyer_min_order_amount": "1000",
    "referral_seller_bonus_amount": "500",
    "referral_bonus_max_discount_percent": "30",
    "site_name": "Marketplace",
    "site_description": "Лучший маркетплейс уникальных товаров",
    "support_email": "support@marketplace.com",
    "yookassa_shop_id": "",
    "yookassa_secret_key": "",
    "cdek_client_id": "",
    "cdek_client_secret": "",
    "order_auto_complete_days": "7",
    "order_auto_delivered_days": "14",
}

DESCRIPTIONS: Dict[str, str] = {
    "global_commission_percent": "Глобальная комиссия платформы, % (применяется если у магазина нет индивидуальной)",
    "enable_premoderation": "Включить премодерацию товаров (true/false)",
    "referral_buyer_bonus_amount": "Бонусных баллов за привлечённого покупателя",
    "referral_buyer_min_order_amount": "Минимальная сумма первой покупки для начисления реферального бонуса",
    "referral_seller_bonus_amount": "Денежное вознаграждение (руб.) за привлечённого продавца",
    "referral_bonus_max_discount_percent": "Макс. % от суммы заказа, который можно покрыть бонусами",
    "site_name": "Название сайта",
    "site_description": "Описание сайта",
    "support_email": "Email службы поддержки",
    "yookassa_shop_id": "YooKassa Shop ID",
    "yookassa_secret_key": "YooKassa Secret Key",
    "cdek_client_id": "CDEK Client ID",
    "cdek_client_secret": "CDEK Client Secret",
    "order_auto_complete_days": "Дней до автозавершения заказа после доставки",
    "order_auto_delivered_days": "Дней до автометки 'доставлен' после отправки",
}


async def get_all_settings(db: AsyncSession) -> Dict[str, Setting]:
    result = await db.execute(select(Setting))
    rows = result.scalars().all()
    stored = {row.key: row for row in rows}

    # Ensure all defaults exist in DB
    for key, default_value in DEFAULTS.items():
        if key not in stored:
            setting = Setting(
                key=key,
                value=default_value,
                description=DESCRIPTIONS.get(key),
            )
            db.add(setting)
            stored[key] = setting

    await db.flush()
    return stored


async def get_setting(db: AsyncSession, key: str) -> str:
    result = await db.execute(select(Setting).where(Setting.key == key))
    setting = result.scalar_one_or_none()
    if setting is None:
        return DEFAULTS.get(key, "")
    return setting.value


async def set_setting(db: AsyncSession, key: str, value: str) -> Setting:
    result = await db.execute(select(Setting).where(Setting.key == key))
    setting = result.scalar_one_or_none()
    if setting is None:
        setting = Setting(
            key=key,
            value=value,
            description=DESCRIPTIONS.get(key),
        )
        db.add(setting)
    else:
        setting.value = value
    await db.flush()
    return setting


async def get_global_commission(db: AsyncSession) -> Decimal:
    val = await get_setting(db, "global_commission_percent")
    return Decimal(val)


async def is_premoderation_enabled(db: AsyncSession) -> bool:
    val = await get_setting(db, "enable_premoderation")
    return val.lower() == "true"


async def get_referral_settings(db: AsyncSession) -> Dict[str, Decimal]:
    keys = [
        "referral_buyer_bonus_amount",
        "referral_buyer_min_order_amount",
        "referral_seller_bonus_amount",
        "referral_bonus_max_discount_percent",
    ]
    out = {}
    for key in keys:
        val = await get_setting(db, key)
        out[key] = Decimal(val)
    return out
