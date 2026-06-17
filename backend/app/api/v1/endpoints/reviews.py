"""
Reviews endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.models import (
    Order, OrderItem, OrderStatus, Product, Review, User,
)
from app.schemas.schemas import ReviewCreate, ReviewOut

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/product/{product_id}", response_model=dict)
async def get_product_reviews(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
):
    query = (
        select(Review)
        .options(selectinload(Review.user))
        .where(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
    )
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    reviews = result.scalars().all()
    return {
        "items": [ReviewOut.model_validate(r) for r in reviews],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }


@router.post("/product/{product_id}", response_model=ReviewOut, status_code=201)
async def create_review(
    product_id: int,
    payload: ReviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify buyer has purchased this product
    purchased = await db.execute(
        select(OrderItem)
        .join(Order)
        .where(
            Order.buyer_id == current_user.id,
            OrderItem.product_id == product_id,
            Order.status == OrderStatus.completed,
        )
    )
    if not purchased.scalar_one_or_none():
        raise HTTPException(
            status_code=403,
            detail="You can only review products you have purchased and received",
        )

    # Check duplicate review
    existing = await db.execute(
        select(Review).where(
            Review.user_id == current_user.id,
            Review.product_id == product_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You have already reviewed this product")

    review = Review(
        user_id=current_user.id,
        product_id=product_id,
        rating=payload.rating,
        text=payload.text,
    )
    db.add(review)
    await db.flush()

    # Recalculate product rating
    avg_result = await db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(Review.product_id == product_id)
    )
    avg_rating, count = avg_result.one()
    await db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(rating=round(avg_rating, 2) if avg_rating else 0, reviews_count=count)
    )

    await db.commit()
    await db.refresh(review)
    await db.refresh(review, ["user"])
    return review
