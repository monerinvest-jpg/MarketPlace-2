"""
Aggregate all v1 routers.
"""
from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.products import router as products_router
from app.api.v1.endpoints.orders import router as orders_router
from app.api.v1.endpoints.shops import router as shops_router
from app.api.v1.endpoints.cart import router as cart_router
from app.api.v1.endpoints.reviews import router as reviews_router
from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.misc import (
    favorites_router,
    reports_router,
    delivery_router,
    categories_router,
    users_router,
)

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(products_router)
api_router.include_router(orders_router)
api_router.include_router(shops_router)
api_router.include_router(cart_router)
api_router.include_router(reviews_router)
api_router.include_router(favorites_router)
api_router.include_router(reports_router)
api_router.include_router(delivery_router)
api_router.include_router(categories_router)
api_router.include_router(admin_router)
