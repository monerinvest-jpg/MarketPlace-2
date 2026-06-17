"""
Seed script: creates superadmin user and populates default settings.
Run once after first migration:
    docker exec marketplace_backend python scripts/seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.config import settings
from app.core.security import get_password_hash
from app.models.models import User, UserRole, Category
from app.services.settings_service import get_all_settings
from app.services.referral_service import ensure_referral_code


async def seed():
    async with AsyncSessionLocal() as db:
        # Create superadmin
        result = await db.execute(
            select(User).where(User.email == settings.FIRST_SUPERUSER_EMAIL)
        )
        if not result.scalar_one_or_none():
            admin = User(
                email=settings.FIRST_SUPERUSER_EMAIL,
                password_hash=get_password_hash(settings.FIRST_SUPERUSER_PASSWORD),
                full_name=settings.FIRST_SUPERUSER_NAME,
                role=UserRole.superadmin,
                is_superuser=True,
                is_staff=True,
                is_active=True,
            )
            db.add(admin)
            await db.flush()
            await ensure_referral_code(admin, db)
            print(f"✓ Superadmin created: {settings.FIRST_SUPERUSER_EMAIL}")
        else:
            print(f"  Superadmin already exists: {settings.FIRST_SUPERUSER_EMAIL}")

        # Populate default settings
        await get_all_settings(db)
        print("✓ Default settings populated")

        # Create default categories
        default_categories = [
            {"name": "Одежда и обувь", "slug": "clothing", "sort_order": 1},
            {"name": "Электроника", "slug": "electronics", "sort_order": 2},
            {"name": "Дом и сад", "slug": "home-garden", "sort_order": 3},
            {"name": "Красота и здоровье", "slug": "beauty-health", "sort_order": 4},
            {"name": "Спорт и отдых", "slug": "sport", "sort_order": 5},
            {"name": "Игрушки и детские товары", "slug": "toys", "sort_order": 6},
            {"name": "Книги и хобби", "slug": "books-hobby", "sort_order": 7},
            {"name": "Handmade", "slug": "handmade", "sort_order": 8},
        ]
        for cat_data in default_categories:
            existing = await db.execute(
                select(Category).where(Category.slug == cat_data["slug"])
            )
            if not existing.scalar_one_or_none():
                cat = Category(**cat_data)
                db.add(cat)

        await db.commit()
        print("✓ Default categories created")
        print("\n✅ Seed complete!")
        print(f"   Admin: {settings.FIRST_SUPERUSER_EMAIL} / {settings.FIRST_SUPERUSER_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
