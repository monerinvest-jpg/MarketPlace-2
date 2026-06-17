"""
Product CRUD endpoints (seller + public).
"""
from typing import Optional
import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import get_current_seller, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.models import (
    Category, Product, ProductImage, ProductStatus, Shop, User,
)
from app.schemas.schemas import ProductCreate, ProductOut, ProductUpdate
from app.services.settings_service import is_premoderation_enabled

router = APIRouter(prefix="/products", tags=["products"])


async def _get_seller_shop(user: User, db: AsyncSession) -> Shop:
    result = await db.execute(select(Shop).where(Shop.owner_id == user.id))
    shop = result.scalar_one_or_none()
    if not shop:
        raise HTTPException(status_code=404, detail="You don't have a shop yet")
    return shop


@router.get("", response_model=dict)
async def list_products(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: Optional[int] = None,
    q: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    sort: Optional[str] = Query("created_at_desc", pattern="^(price_asc|price_desc|rating_desc|created_at_desc|views_desc)$"),
):
    """Public product catalog with search, filters, pagination."""
    query = (
        select(Product)
        .options(selectinload(Product.images))
        .where(Product.status == ProductStatus.active)
    )

    if category_id:
        query = query.where(Product.category_id == category_id)
    if q:
        query = query.where(
            or_(
                Product.title.ilike(f"%{q}%"),
                Product.description.ilike(f"%{q}%"),
            )
        )
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if min_rating is not None:
        query = query.where(Product.rating >= min_rating)

    # Sorting
    sort_map = {
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
        "rating_desc": Product.rating.desc(),
        "created_at_desc": Product.created_at.desc(),
        "views_desc": Product.views_count.desc(),
    }
    query = query.order_by(sort_map.get(sort, Product.created_at.desc()))

    total_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = total_result.scalar_one()

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    products = result.scalars().all()

    return {
        "items": [ProductOut.model_validate(p) for p in products],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.images))
        .where(Product.id == product_id, Product.status == ProductStatus.active)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Increment view counter
    await db.execute(
        update(Product).where(Product.id == product_id).values(views_count=Product.views_count + 1)
    )
    return product


# ─── Seller endpoints ─────────────────────────────────────────────────────────

@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller),
):
    shop = await _get_seller_shop(current_user, db)

    # Determine initial status based on premoderation setting
    premod = await is_premoderation_enabled(db)
    initial_status = ProductStatus.pending if premod else ProductStatus.active

    product = Product(
        shop_id=shop.id,
        category_id=payload.category_id,
        title=payload.title,
        description=payload.description,
        price=payload.price,
        compare_at_price=payload.compare_at_price,
        quantity=payload.quantity,
        weight_g=payload.weight_g,
        status=initial_status,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.put("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller),
):
    shop = await _get_seller_shop(current_user, db)
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.shop_id == shop.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller),
):
    shop = await _get_seller_shop(current_user, db)
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.shop_id == shop.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    await db.delete(product)
    await db.commit()


@router.post("/{product_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    is_main: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller),
):
    shop = await _get_seller_shop(current_user, db)
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.shop_id == shop.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4()}.{ext}"
    upload_path = os.path.join(settings.UPLOAD_DIR, "products")
    os.makedirs(upload_path, exist_ok=True)
    full_path = os.path.join(upload_path, filename)

    contents = await file.read()
    with open(full_path, "wb") as f:
        f.write(contents)

    if is_main:
        # Unset other main images
        await db.execute(
            update(ProductImage)
            .where(ProductImage.product_id == product_id)
            .values(is_main=False)
        )

    image = ProductImage(
        product_id=product_id,
        url=f"/uploads/products/{filename}",
        is_main=is_main,
    )
    db.add(image)
    await db.commit()
    return {"url": image.url}


@router.get("/seller/my", response_model=dict)
async def get_my_products(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_seller),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = None,
):
    shop = await _get_seller_shop(current_user, db)
    query = select(Product).options(selectinload(Product.images)).where(Product.shop_id == shop.id)
    if status_filter:
        query = query.where(Product.status == status_filter)
    query = query.order_by(Product.created_at.desc())

    total_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = total_result.scalar_one()
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    products = result.scalars().all()

    return {
        "items": [ProductOut.model_validate(p) for p in products],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-total // page_size)),
    }
