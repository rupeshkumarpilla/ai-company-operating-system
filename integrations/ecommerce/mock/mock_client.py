"""Offline stand-in for the Shopify Admin API orders endpoint (no network, read-only, synthetic data).

Mirrors `GET /admin/api/<version>/orders.json?status=any&created_at_min=...&created_at_max=...`:
returns {"orders": [...]}. Writes are refused: product and price changes need a human approval gate.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent


class MockShop:
    read_only = True

    def get_orders(self, created_at_min=None, created_at_max=None):
        """Orders whose local date (created_at[:10]) is within [min, max] (YYYY-MM-DD, inclusive)."""
        orders = json.loads((HERE / "orders.json").read_text(encoding="utf-8"))["orders"]
        day = lambda o: o["created_at"][:10]
        return {"orders": [o for o in orders
                           if (not created_at_min or day(o) >= created_at_min)
                           and (not created_at_max or day(o) <= created_at_max)]}

    def update_product(self, *args, **kwargs):
        raise PermissionError("writes are disabled: product and price changes require a human approval gate")

    def create_discount(self, *args, **kwargs):
        raise PermissionError("writes are disabled: discounts require a human approval gate")
