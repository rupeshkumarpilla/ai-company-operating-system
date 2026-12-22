"""Offline stand-in for the HubSpot CRM v3 deals endpoint (no network, read-only, synthetic data)."""
import json
from pathlib import Path

HERE = Path(__file__).parent


class MockCRM:
    read_only = True

    def get_deals(self, properties=None):
        data = json.loads((HERE / "deals.json").read_text(encoding="utf-8"))
        if properties:
            data["results"] = [{"id": d["id"], "properties": {k: d["properties"].get(k) for k in properties}}
                               for d in data["results"]]
        return data

    def update_deal(self, *args, **kwargs):
        raise PermissionError("writes are disabled: CRM record changes require a human approval gate")
