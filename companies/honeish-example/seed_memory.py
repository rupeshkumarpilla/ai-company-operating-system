#!/usr/bin/env python3
"""Rebuild the SYNTHETIC example memory store (companies/honeish-example/memory). Not real HONEISH data:
every note says so. Usage: python3 companies/honeish-example/seed_memory.py  (refuses if the store exists)."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
STORE = HERE / "memory"
MEM = ROOT / "skills/shared/company-memory/scripts/memory.py"
S = "SYNTHETIC EXAMPLE — not real HONEISH data."
NOTES = [
    ("entity", "SKU-A", {"date": "2026-11-01", "tags": "product,honey", "links": "supplier-gamma,supplier-alpha"},
     "Main honey jar in the practice data (tests/fixtures). Fast mover, about 6 units/day."),
    ("entity", "Supplier Gamma", {"date": "2026-11-01", "tags": "supplier"},
     "10-day lead time, higher unit price than Alpha."),
    ("entity", "Supplier Alpha", {"date": "2026-11-01", "tags": "supplier"},
     "Cheapest qualified supplier, MOQ 500 units (about 83 days of SKU-A), 21-day lead time."),
    ("entity", "Margin floor", {"date": "2026-11-01", "tags": "finance,pricing"},
     "Minimum gross margin 35 % (company.json constraints.min_gross_margin_pct)."),
    ("decision", "No blanket December discount",
     {"date": "2026-12-01", "owner": "finance-lead", "tags": "pricing,promotion", "links": "sku-a,margin-floor",
      "source": "tests/fixtures/costs.csv"},
     "Rejected a 10 % discount on all products: the breakeven volume uplift is not credible and two SKUs would "
     "drop below the margin floor. Allowed: clearance on slow SKU-C only."),
    ("decision", "Choose Gamma as primary jar supplier",
     {"date": "2026-12-02", "owner": "operations-manager", "tags": "supplier,sourcing",
      "links": "sku-a,supplier-gamma,supplier-alpha"},
     "Alpha and Gamma nearly tied on score; SKU-A had about 7 days of cover against Alpha's 21-day lead time, so "
     "Gamma (10 days) for the next order; Alpha as backup after a food-safety certificate check."),
    ("action", "Reorder SKU-A from Gamma",
     {"date": "2026-12-02", "owner": "operations-manager", "due": "2026-12-05", "tags": "inventory",
      "links": "sku-a,supplier-gamma,choose-gamma-as-primary-jar-supplier"},
     "Draft the purchase order for owner approval; quantity from inventory-risk-analysis."),
    ("action", "Collect Alpha food-safety certificate",
     {"date": "2026-12-02", "owner": "operations-manager", "due": "2027-01-15", "tags": "supplier,quality",
      "links": "supplier-alpha"},
     "Due diligence before Alpha becomes the backup supplier."),
    ("lesson", "Discounts hide volume problems",
     {"date": "2026-12-03", "tags": "pricing,sales", "links": "no-blanket-december-discount"},
     "October revenue was flat because price and mix rose while units fell; a discount would not win back lost "
     "customers."),
]


def main():
    if STORE.exists():
        raise SystemExit(f"{STORE} exists; remove it first to rebuild")
    for type_, title, opts, body in NOTES:
        cmd = [sys.executable, str(MEM), "--store", str(STORE), "add", "--type", type_, "--title", title,
               "--body", f"{S} {body}"]
        for k, v in opts.items():
            cmd += [f"--{k}", v]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    subprocess.run([sys.executable, str(MEM), "--store", str(STORE), "graph"], check=True, capture_output=True)
    print(f"seeded {len(NOTES)} synthetic notes in {STORE}")


if __name__ == "__main__":
    main()
