"""
Favorites, reports, delivery, categories, user profile endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.models import Category, Favorite, Product, Report, User
from app.schemas.schemas import (
    CategoryOut, DeliveryCalculateRequest, DeliveryCalculateResponse,
    ProductListOut, ReportCreate, ReportOut, UserOut, UserUpdate,
)
from app.services.delivery_service import get_delivery_gateway

# ─── Favorites ────────────────────────────────────────────────────────────────
favorites_router = APIRouter(prefix="/favorites", tags=["favorites"])


@favorites_router.get("", response_model=list[ProductListOut])
async def get_favorites(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Favorite)
        .options(selectinload(Favorite.product).selectinload(Product.images))
        .where(Favorite.user_id == current_user.id)
    )
    return [f.product for f in result.scalars().all()]


@favorites_router.post("/{product_id}", status_code=201)
async def add_favorite(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(Favorite).where(Favorite.user_id == current_user.id, Favorite.product_id == product_id)
    )
    if existing.scalar_one_or_none():
        return {"status": "already_added"}
    db.add(Favorite(user_id=current_user.id, product_id=product_id))
    await db.commit()
    return {"status": "added"}


@favorites_router.delete("/{product_id}", status_code=204)
async def remove_favorite(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Favorite).where(Favorite.user_id == current_user.id, Favorite.product_id == product_id)
    )
    fav = result.scalar_one_or_none()
    if fav:
        await db.delete(fav)
        await db.commit()


# ─── Reports ──────────────────────────────────────────────────────────────────
reports_router = APIRouter(prefix="/reports", tags=["reports"])


@reports_router.post("", response_model=ReportOut, status_code=201)
async def create_report(
    payload: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = Report(
        reporter_id=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report


# ─── Delivery ─────────────────────────────────────────────────────────────────
delivery_router = APIRouter(prefix="/delivery", tags=["delivery"])


@delivery_router.post("/calculate", response_model=DeliveryCalculateResponse)
async def calculate_delivery(payload: DeliveryCalculateRequest):
    gw = get_delivery_gateway()
    rate = await gw.calculate_rate(payload.city_from, payload.city_to, payload.weight_g)
    return DeliveryCalculateResponse(
        cost=rate.cost,
        estimated_days=rate.estimated_days,
        service=rate.service,
    )


# ─── Categories (public) ──────────────────────────────────────────────────────
categories_router = APIRouter(prefix="/categories", tags=["categories"])


@categories_router.get("", response_model=list[CategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Category)
        .options(selectinload(Category.children))
        .where(Category.parent_id == None)  # noqa: E711
        .order_by(Category.sort_order)
    )
    return result.scalars().all()


@categories_router.get("/{slug}", response_model=CategoryOut)
async def get_category(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Category)
        .options(selectinload(Category.children))
        .where(Category.slug == slug)
    )
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat


# ─── User profile ─────────────────────────────────────────────────────────────
users_router = APIRouter(prefix="/users", tags=["users"])


@users_router.get("/me", response_model=UserOut)
async def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@users_router.patch("/me", response_model=UserOut)
async def update_profile(
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.core.security import get_password_hash
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "password":
            current_user.password_hash = get_password_hash(value)
        else:
            setattr(current_user, field, value)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@users_router.get("/me/referral-stats")
async def get_referral_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import func
    from app.models.models import Referral
    from app.services.referral_service import ensure_referral_code

    code = await ensure_referral_code(current_user, db)
    await db.commit()

    total_referred = (
        await db.execute(
            select(func.count(Referral.id)).where(Referral.referrer_id == current_user.id)
        )
    ).scalar_one()

    paid_rewards = (
        await db.execute(
            select(func.count(Referral.id)).where(
                Referral.referrer_id == current_user.id,
                Referral.reward_paid == True,  # noqa: E712
            )
        )
    ).scalar_one()

    return {
        "referral_code": code,
        "referral_link": f"https://marketplace.com/register?ref={code}",
        "total_referred": total_referred,
        "paid_rewards": paid_rewards,
        "bonus_balance": current_user.bonus_balance,
        "balance": current_user.balance,
    }


@users_router.get("/me/balance-history")
async def get_balance_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.models import BalanceTransaction
    result = await db.execute(
        select(BalanceTransaction)
        .where(BalanceTransaction.user_id == current_user.id)
        .order_by(BalanceTransaction.created_at.desc())
        .limit(50)
    )
    from app.schemas.schemas import BalanceTransactionOut
    return [BalanceTransactionOut.model_validate(tx) for tx in result.scalars().all()]
