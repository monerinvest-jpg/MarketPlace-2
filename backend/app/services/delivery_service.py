"""
Delivery gateway abstraction.
Concrete implementations: CDEK (API 2.0), Boxberry (stub).
"""
import time
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional

import httpx

from app.core.config import settings


class DeliveryRate:
    def __init__(self, cost: Decimal, estimated_days: int, service: str):
        self.cost = cost
        self.estimated_days = estimated_days
        self.service = service


class BaseDeliveryGateway(ABC):
    @abstractmethod
    async def calculate_rate(
        self,
        city_from: str,
        city_to: str,
        weight_g: int,
    ) -> DeliveryRate:
        ...


# ─── CDEK ──────────────────────────────────────────────────────────────────────

class CDEKGateway(BaseDeliveryGateway):
    """
    CDEK API 2.0 implementation.
    Uses the test environment URL by default; swap to production in settings.
    """
    AUTH_URL = "https://api.edu.cdek.ru/v2/oauth/token"

    _token: Optional[str] = None
    _token_expires: float = 0.0

    def __init__(self, client_id: str, client_secret: str, api_url: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.api_url = api_url

    async def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires - 60:
            return self._token

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.AUTH_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
                timeout=15,
            )
            if resp.status_code != 200:
                # Fall back to mock when credentials are missing/invalid
                return "mock_token"

            data = resp.json()
            self.__class__._token = data["access_token"]
            self.__class__._token_expires = time.time() + data.get("expires_in", 3600)
            return self._token

    async def calculate_rate(
        self,
        city_from: str,
        city_to: str,
        weight_g: int,
    ) -> DeliveryRate:
        """
        Calculate delivery cost via CDEK tariff calculator.
        Falls back to a simple mock formula when credentials are not configured.
        """
        if not self.client_id:
            return self._mock_rate(city_from, city_to, weight_g)

        try:
            token = await self._get_token()
            if token == "mock_token":
                return self._mock_rate(city_from, city_to, weight_g)

            payload = {
                "type": 1,  # Online-shop tariff
                "tariff_code": 136,  # Door to door
                "from_location": {"city": city_from, "country_code": "RU"},
                "to_location": {"city": city_to, "country_code": "RU"},
                "packages": [{"weight": weight_g, "length": 20, "width": 20, "height": 20}],
            }
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{self.api_url}/calculator/tariff",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                    timeout=15,
                )
                if resp.status_code != 200:
                    return self._mock_rate(city_from, city_to, weight_g)

                data = resp.json()
                total = data.get("total_sum", 300)
                period = data.get("calendar_max", 5)
                return DeliveryRate(
                    cost=Decimal(str(total)).quantize(Decimal("0.01")),
                    estimated_days=period,
                    service="cdek",
                )
        except Exception:
            return self._mock_rate(city_from, city_to, weight_g)

    def _mock_rate(self, city_from: str, city_to: str, weight_g: int) -> DeliveryRate:
        """Simple mock: base 200 + 100 per kg."""
        weight_kg = weight_g / 1000
        cost = Decimal("200") + Decimal(str(round(weight_kg * 100, 2)))
        # Same city = 3 days, otherwise 7
        days = 3 if city_from.lower() == city_to.lower() else 7
        return DeliveryRate(cost=cost, estimated_days=days, service="cdek_mock")


# ─── Boxberry stub ─────────────────────────────────────────────────────────────

class BoxberryGateway(BaseDeliveryGateway):
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def calculate_rate(self, city_from: str, city_to: str, weight_g: int) -> DeliveryRate:
        raise NotImplementedError("Boxberry gateway is not yet configured")


def get_delivery_gateway() -> BaseDeliveryGateway:
    return CDEKGateway(
        client_id=settings.CDEK_CLIENT_ID,
        client_secret=settings.CDEK_CLIENT_SECRET,
        api_url=settings.CDEK_API_URL,
    )
