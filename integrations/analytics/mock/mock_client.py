"""Offline stand-in for the GA4 Data API runReport call (no network, read-only, synthetic data)."""
import json
from pathlib import Path

HERE = Path(__file__).parent


class MockGA4:
    read_only = True

    def run_report(self, property_id=None, **request):
        """Returns the bundled synthetic report whatever the request (property id is ignored)."""
        return json.loads((HERE / "report.json").read_text(encoding="utf-8"))
