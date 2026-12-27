"""Small client for the WarehouseOS API. The token is saved in ~/.wos.json."""
import json
import os
from pathlib import Path

import httpx

CONFIG = Path(os.environ.get("WOS_CONFIG", Path.home() / ".wos.json"))


class CliError(Exception):
    pass


def check(response: httpx.Response):
    if response.is_error:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise CliError(f"{response.status_code}: {detail}")
    return response.json()


def login(url: str, email: str, password: str) -> str:
    url = url.rstrip("/")
    data = check(httpx.post(f"{url}/api/v1/auth/login",
                            json={"email": email, "password": password}, timeout=30))
    if not data["organizations"]:
        raise CliError("This account has no organization.")
    org = data["organizations"][0]
    CONFIG.touch(mode=0o600, exist_ok=True)
    CONFIG.write_text(json.dumps({"url": url, "token": data["token"], "org": org["id"]}))
    return org["name"]


class Warehouse:
    def __init__(self):
        if not CONFIG.exists():
            raise CliError("Not signed in. Run: wos login")
        cfg = json.loads(CONFIG.read_text())
        self.http = httpx.Client(
            base_url=f"{cfg['url']}/api/v1/organizations/{cfg['org']}",
            headers={"Authorization": f"Bearer {cfg['token']}"}, timeout=75)

    def get(self, path: str, **params):
        return check(self.http.get(path, params=params))

    def post(self, path: str, body: dict | None = None):
        return check(self.http.post(path, json=body))

    def patch(self, path: str, body: dict):
        return check(self.http.patch(path, json=body))

    def products(self) -> list[dict]:
        items, skip = [], 0
        while True:
            page = self.get("/products/", skip=skip, limit=100)
            items += page
            if len(page) < 100:
                return items
            skip += 100

    def warehouses(self) -> list[dict]:
        return self.get("/warehouses/")

    def product_by_sku(self, sku: str) -> dict:
        for product in self.products():
            if product["sku"] == sku:
                return product
        raise CliError(f"No product with SKU {sku!r}.")

    def warehouse_by_code(self, code: str) -> dict:
        for warehouse in self.warehouses():
            if warehouse["code"].lower() == code.lower():
                return warehouse
        raise CliError(f"No warehouse with code {code!r}.")

    def stock_by_sku(self, warehouse_code: str) -> dict[str, int]:
        """Whole units per SKU in one warehouse. Active products only."""
        warehouse = self.warehouse_by_code(warehouse_code)
        skus = {p["id"]: p["sku"] for p in self.products() if p["is_active"]}
        rows = self.get("/inventory/", warehouse_id=warehouse["id"])
        return {skus[r["product_id"]]: int(float(r["quantity"]))
                for r in rows if r["product_id"] in skus}
