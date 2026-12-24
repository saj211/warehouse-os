
import httpx


class WooCommerceClient:

    def __init__(
        self,
        store_url: str,
        consumer_key: str,
        consumer_secret: str
    ):

        self.base_url = (
            store_url.rstrip("/")
            + "/wp-json/wc/v3"
        )

        self.auth = (
            consumer_key,
            consumer_secret
        )

        self.timeout = 20.0

        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            auth=self.auth
        )

    async def get_products(
        self,
        page: int = 1,
        per_page: int = 100
    ):

        response = await self.client.get(
            f"{self.base_url}/products",
            params={
                "page": page,
                "per_page": per_page
            }
        )

        response.raise_for_status()

        return response.json()

    async def get_order(
        self,
        order_id: int
    ):

        response = await self.client.get(
            f"{self.base_url}/orders/{order_id}"
        )

        response.raise_for_status()

        return response.json()

    async def close(self):

        await self.client.aclose()
