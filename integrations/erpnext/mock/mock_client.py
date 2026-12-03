"""Offline stand-in for the ERPNext REST API used by tests (no network, read-only).

Mirrors the shape of `GET /api/resource/<DocType>?fields=[...]` responses: {"data": [...]}.
Only the doctypes needed by the bundled analyses are provided. Synthetic data only.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
DOCTYPES = {"Bin": "bins.json"}


class MockERPNext:
    read_only = True

    def get_list(self, doctype, fields=None):
        if doctype not in DOCTYPES:
            raise KeyError(f"mock has no data for doctype {doctype}")
        rows = json.loads((HERE / DOCTYPES[doctype]).read_text())
        if fields:
            rows = [{k: r.get(k) for k in fields} for r in rows]
        return {"data": rows}

    def insert(self, *args, **kwargs):
        raise PermissionError("writes are disabled: ERP writes require a human approval gate")
