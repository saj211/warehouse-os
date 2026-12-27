"""Marketplace adapters. Each one lists its items by SKU and writes a new stock number.

Endpoints follow the open-source iranian-marketplaces-sdk (MIT). Check them against the
official seller documentation before using real credentials.
"""
import os
from dataclasses import dataclass

import httpx

from wos.api import CliError


@dataclass
class Listing:
    sku: str
    stock: int
    ref: dict  # whatever the adapter needs to update this item


def env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise CliError(f"Set the environment variable {name}.")
    return value


class Digikala:
    """Match key: the variant's supplier_code must equal your WarehouseOS SKU."""

    def __init__(self):
        base = os.environ.get("DIGIKALA_BASE_URL", "https://seller.digikala.com/open-api/v1")
        self.http = httpx.Client(
            base_url=base, timeout=30,
            headers={"Authorization": f"Bearer {env('DIGIKALA_TOKEN')}",
                     "Content-Type": "application/json"})

    def listings(self) -> list[Listing]:
        result, page = [], 1
        while True:
            response = self.http.get("/variants", params={"page": page, "size": 50})
            response.raise_for_status()
            data = response.json()["data"]
            result += [Listing(str(v["supplier_code"]).strip(), v["marketplace_seller_stock"],
                               {"id": v["id"]})
                       for v in data["items"] if v.get("supplier_code")]
            if page >= data["pager"]["total_pages"]:
                return result
            page += 1

    def set_stock(self, item: Listing, quantity: int) -> None:
        response = self.http.put(f"/variants/{item.ref['id']}", json={"seller_stock": quantity})
        response.raise_for_status()


class SnappShop:
    """Match key: the product's sku must equal your WarehouseOS SKU."""

    def __init__(self):
        base = os.environ.get("SNAPPSHOP_BASE_URL", "https://apix.snappshop.ir/automation/v1")
        self.path = f"/vendors/{env('SNAPPSHOP_SELLER_ID')}/products"
        # Snapp Shop uses User-Agent to carry the account's unique code.
        self.http = httpx.Client(
            base_url=base, timeout=30,
            headers={"Authorization": f"Bearer {env('SNAPPSHOP_TOKEN')}",
                     "User-Agent": env("SNAPPSHOP_UNIQUE_CODE")})

    def listings(self) -> list[Listing]:
        result, page = [], 1
        while True:
            response = self.http.get(self.path, params={"page": page, "per_page": 50})
            response.raise_for_status()
            body = response.json()
            result += [Listing(str(p["sku"]).strip(), p["stock"],
                               {"id": p["id"], "sku": p["sku"], "price": p["price"]})
                       for p in body["data"] if p.get("sku")]
            if page >= body["meta"]["pagination"]["total_pages"]:
                return result
            page += 1

    def set_stock(self, item: Listing, quantity: int) -> None:
        # The API requires a price; send back the one just read, unchanged.
        response = self.http.patch(self.path, json=[{**item.ref, "stock": quantity}])
        response.raise_for_status()
        # One result per product: a 200 can still contain a failure.
        for result in response.json():
            if result.get("status") in (False, "failed", "error"):
                raise CliError(f"Snapp Shop rejected {item.sku}: {result}")


CHANNELS = {"digikala": Digikala, "snappshop": SnappShop}


def plan(stock: dict[str, int], listings: list[Listing]) -> list[tuple[Listing, int]]:
    """Listings whose stock differs. SKUs unknown to the warehouse are never touched."""
    seen, duplicates = set(), set()
    for item in listings:
        (duplicates if item.sku in seen else seen).add(item.sku)
    return [(item, stock[item.sku]) for item in listings
            if item.sku in stock and item.sku not in duplicates
            and item.stock != stock[item.sku]]
