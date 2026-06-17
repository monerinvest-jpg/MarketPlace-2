"""
Payment gateway abstraction.
Concrete implementations: YooKassa, CloudPayments (stub).
"""
import hashlib
import hmac
import json
import uuid
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional

import httpx

from app.core.config import settings


class PaymentResult:
    def __init__(self, gateway_payment_id: str, confirmation_url: str, status: str):
        self.gateway_payment_id = gateway_payment_id
        self.confirmation_url = confirmation_url
        self.status = status


class BasePaymentGateway(ABC):
    @abstractmethod
    async def create_payment(
        self,
        order_id: int,
        amount: Decimal,
        description: str,
        return_url: str,
    ) -> PaymentResult:
        ...

    @abstractmethod
    async def refund_payment(
        self,
        gateway_payment_id: str,
        amount: Decimal,
    ) -> bool:
        ...

    @abstractmethod
    def verify_webhook(self, body: bytes, headers: dict) -> bool:
        ...


class YooKassaGateway(BasePaymentGateway):
    BASE_URL = "https://api.yookassa.ru/v3"

    def __init__(self, shop_id: str, secret_key: str, return_url: str):
        self.shop_id = shop_id
        self.secret_key = secret_key
        self.return_url = return_url

    def _auth(self):
        import base64
        cred = f"{self.shop_id}:{self.secret_key}"
        return base64.b64encode(cred.encode()).decode()

    async def create_payment(
        self,
        order_id: int,
        amount: Decimal,
        description: str,
        return_url: str,
    ) -> PaymentResult:
        idempotency_key = str(uuid.uuid4())
        payload = {
            "amount": {"value": str(amount), "currency": "RUB"},
            "confirmation": {"type": "redirect", "return_url": return_url or self.return_url},
            "description": description,
            "metadata": {"order_id": str(order_id)},
            "capture": True,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/payments",
                json=payload,
                headers={
                    "Authorization": f"Basic {self._auth()}",
                    "Idempotence-Key": idempotency_key,
                    "Content-Type": "application/json",
                },
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

        return PaymentResult(
            gateway_payment_id=data["id"],
            confirmation_url=data["confirmation"]["confirmation_url"],
            status=data["status"],
        )

    async def refund_payment(self, gateway_payment_id: str, amount: Decimal) -> bool:
        idempotency_key = str(uuid.uuid4())
        payload = {
            "amount": {"value": str(amount), "currency": "RUB"},
            "payment_id": gateway_payment_id,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/refunds",
                json=payload,
                headers={
                    "Authorization": f"Basic {self._auth()}",
                    "Idempotence-Key": idempotency_key,
                    "Content-Type": "application/json",
                },
                timeout=30,
            )
            return resp.status_code in (200, 201)

    def verify_webhook(self, body: bytes, headers: dict) -> bool:
        """
        YooKassa sends an IP-based check, not HMAC.
        In production, verify the IP is from YooKassa's range.
        Here we just validate JSON structure.
        """
        try:
            data = json.loads(body)
            return "object" in data and "type" in data
        except Exception:
            return False


class CloudPaymentsGateway(BasePaymentGateway):
    """Stub implementation of CloudPayments gateway."""

    def __init__(self, public_id: str, api_secret: str):
        self.public_id = public_id
        self.api_secret = api_secret

    async def create_payment(self, order_id, amount, description, return_url) -> PaymentResult:
        raise NotImplementedError("CloudPayments gateway is not yet configured")

    async def refund_payment(self, gateway_payment_id, amount) -> bool:
        raise NotImplementedError("CloudPayments gateway is not yet configured")

    def verify_webhook(self, body, headers) -> bool:
        raise NotImplementedError("CloudPayments gateway is not yet configured")


def get_payment_gateway() -> BasePaymentGateway:
    """Factory: returns configured payment gateway from settings."""
    return YooKassaGateway(
        shop_id=settings.YOOKASSA_SHOP_ID,
        secret_key=settings.YOOKASSA_SECRET_KEY,
        return_url=settings.YOOKASSA_RETURN_URL,
    )
