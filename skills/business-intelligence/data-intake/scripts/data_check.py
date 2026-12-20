#!/usr/bin/env python3
"""Check and normalise a business data export before any analysis (stdlib only).

Real exports (Shopify, ERPNext, spreadsheets) differ from the analysis scripts' expected columns. This maps
column names to the canonical ones, parses dates and numbers (incl. "1.234,56" and currency symbols), and
reports what would silently distort an analysis: missing columns, unparseable values, duplicates, returns,
mixed currencies, stale data, and personal-data columns. Optionally writes a clean canonical CSV.

Usage:
  data_check.py <file.csv> --kind sales|costs|stock|suppliers [--map map.json] [--max-age-days 35]
                [--today YYYY-MM-DD] [--write-clean out.csv] [--json]
  map.json: {"canonical_column": "their column name", ...} overrides the automatic mapping.
Exit 0 = usable (warnings allowed), 1 = blocking problems (fix before analysis), 2 = cannot read.
"""
import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

SCHEMAS = {
    "sales": {"required": ["date", "sku", "qty", "revenue"], "optional": ["channel", "region", "customer", "currency"],
              "dates": ["date"], "numbers": ["qty", "revenue"]},
    "costs": {"required": ["sku", "unit_cogs"], "optional": ["unit_shipping", "unit_fees"],
              "dates": [], "numbers": ["unit_cogs", "unit_shipping", "unit_fees"]},
    "stock": {"required": ["sku", "on_hand", "avg_daily_demand", "lead_time_days"],
              "optional": ["on_order", "unit_cost", "expiry_date"], "dates": ["expiry_date"],
              "numbers": ["on_hand", "on_order", "lead_time_days", "avg_daily_demand", "unit_cost"]},
    "suppliers": {"required": ["supplier", "unit_price", "lead_time_days"],
                  "optional": ["on_time_rate", "defect_rate", "moq", "payment_terms_days"], "dates": [],
                  "numbers": ["unit_price", "lead_time_days", "on_time_rate", "defect_rate", "moq",
                              "payment_terms_days"]},
}
SYNONYMS = {
    "date": ["date", "order date", "order_date", "created at", "created_at", "posting date", "posting_date",
             "invoice date", "transaction date", "day", "paid at"],
    "sku": ["sku", "item", "item code", "item_code", "product", "product id", "variant sku", "lineitem sku",
            "product code", "article"],
    "qty": ["qty", "quantity", "units", "lineitem quantity", "units sold", "net quantity", "stock qty"],
    "revenue": ["revenue", "total", "line total", "net sales", "amount", "net amount", "base net amount",
                "sales", "lineitem price total", "gross sales"],
    "channel": ["channel", "sales channel", "source", "order source"],
    "region": ["region", "territory", "shipping province", "state", "country", "shipping country"],
    "customer": ["customer", "customer id", "customer_id", "customer name", "client", "buyer"],
    "currency": ["currency", "currency code"],
    "unit_cogs": ["unit_cogs", "cogs", "unit cost", "cost per unit", "valuation rate", "cost"],
    "unit_shipping": ["unit_shipping", "shipping", "shipping cost", "freight"],
    "unit_fees": ["unit_fees", "fees", "transaction fees", "payment fees"],
    "on_hand": ["on_hand", "on hand", "actual qty", "actual_qty", "available", "stock", "inventory"],
    "on_order": ["on_order", "on order", "ordered qty", "ordered_qty", "incoming"],
    "avg_daily_demand": ["avg_daily_demand", "daily demand", "avg daily sales", "daily usage"],
    "lead_time_days": ["lead_time_days", "lead time", "lead time days", "lead_time"],
    "unit_cost": ["unit_cost", "unit cost", "valuation rate", "cost"],
    "expiry_date": ["expiry_date", "expiry", "best before", "best_before", "bbe"],
    "supplier": ["supplier", "vendor", "supplier name"],
    "unit_price": ["unit_price", "price", "rate", "unit price", "quoted price"],
    "on_time_rate": ["on_time_rate", "on time rate", "otif", "on time %"],
    "defect_rate": ["defect_rate", "defect rate", "defects %", "reject rate"],
    "moq": ["moq", "minimum order", "min order qty"],
    "payment_terms_days": ["payment_terms_days", "payment terms", "terms days"],
}
PII = re.compile(r"(e-?mail|phone|mobile|address|street|zip|postcode|postal|first.?name|last.?name|"
                 r"full.?name|billing name|shipping name|\bname\b)", re.I)
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%b %d, %Y"]


def norm(h):
    return re.sub(r"[\s_]+", " ", h.strip().lower())


def parse_number(v):
    s = (v or "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d,.\-]", "", s.strip("()"))
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        s = s.replace(",", ".") if len(parts) == 2 and len(parts[1]) != 3 else s.replace(",", "")
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def parse_date(v, fmt=None):
    s = (v or "").strip()[:19]
    if not s:
        return None
    for f in [fmt] if fmt else DATE_FORMATS:
        try:
            cut = s if "%b" in f else s[:len(dt.datetime(2000, 12, 31).strftime(f))]
            return dt.datetime.strptime(cut, f).date()
        except ValueError:
            continue
    return None


def pick_date_format(values):
    """Day-first vs month-first: choose the format that parses every sample (ambiguity reported)."""
    ok = [f for f in DATE_FORMATS if all(parse_date(v, f) for v in values if v.strip())]
    return ok[0] if ok else None, len([f for f in ok if f in ("%d/%m/%Y", "%m/%d/%Y")]) == 2


def build_map(headers, kind, override):
    schema = SCHEMAS[kind]
    mapping, used = {}, set()
    for canon in schema["required"] + schema["optional"]:
        if canon in override:
            if override[canon] in headers:
                mapping[canon] = override[canon]
                used.add(override[canon])
            continue
        for h in headers:
            if h not in used and norm(h) in [norm(x) for x in SYNONYMS.get(canon, [canon])]:
                mapping[canon] = h
                used.add(h)
                break
    return mapping


def check(path: Path, kind, override=None, max_age=35, today=None, write_clean=None):
    today = today or dt.date.today()
    rep = {"file": str(path), "kind": kind, "blocking": [], "warnings": [], "info": {}}
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    if "�" in text:
        rep["warnings"].append("file is not valid UTF-8; some characters were replaced")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    headers = list(rows[0].keys()) if rows else next(csv.reader(text.splitlines()[:1]), [])
    mapping = build_map(headers, kind, override or {})
    schema = SCHEMAS[kind]
    rep["info"].update(rows=len(rows), delimiter=getattr(dialect, "delimiter", ","), mapping=mapping,
                       unmapped_columns=[h for h in headers if h not in mapping.values()])
    missing = [c for c in schema["required"] if c not in mapping]
    if missing:
        rep["blocking"].append(f"required columns not found: {missing} (pass --map to name them)")
    if not rows:
        rep["blocking"].append("no data rows")
    pii = [h for h in headers if PII.search(h)]
    if pii:
        rep["warnings"].append(f"personal-data columns present: {pii} — drop them before sharing or storing; "
                               "use a customer id instead")
    if rep["blocking"]:
        return rep, []
    fmts = {}
    for c in schema["dates"]:
        if c in mapping:
            f, ambiguous = pick_date_format([r[mapping[c]] or "" for r in rows[:500]])
            fmts[c] = f
            if ambiguous:
                rep["warnings"].append(f"{c}: day/month order is ambiguous in every sample; assumed {f} — confirm")
    clean, bad = [], {c: 0 for c in schema["numbers"] + schema["dates"]}
    for r in rows:
        out = {}
        for canon, src in mapping.items():
            v = r.get(src, "")
            if canon in schema["numbers"]:
                x = parse_number(v)
                if x is None and v.strip():
                    bad[canon] += 1
                out[canon] = "" if x is None else (int(x) if x.is_integer() and canon in ("qty", "on_hand", "on_order", "moq") else round(x, 4))
            elif canon in schema["dates"]:
                d = parse_date(v, fmts.get(canon))
                if d is None and v.strip():
                    bad[canon] += 1
                out[canon] = d.isoformat() if d else ""
            else:
                out[canon] = (v or "").strip()
        clean.append(out)
    for c, n in bad.items():
        if n:
            share = n / len(rows)
            (rep["blocking"] if share > 0.02 else rep["warnings"]).append(
                f"{c}: {n} value(s) ({share:.1%}) could not be parsed")
    keyset = [tuple(sorted(r.items())) for r in clean]
    dups = len(keyset) - len(set(keyset))
    if dups:
        rep["warnings"].append(f"{dups} exact duplicate row(s) — export overlap? removed in clean output")
    if kind == "sales":
        neg = [r for r in clean if isinstance(r.get("qty"), (int, float)) and r["qty"] < 0]
        if neg:
            rep["warnings"].append(f"{len(neg)} return/refund line(s) (negative qty) — analyses net them; say so")
        dates = sorted(r["date"] for r in clean if r.get("date"))
        if dates:
            first, last = dates[0], dates[-1]
            age = (today - dt.date.fromisoformat(last)).days
            months = len({d[:7] for d in dates})
            rep["info"].update(first_date=first, last_date=last, months=months, data_age_days=age,
                               revenue_total=round(sum(r["revenue"] for r in clean if isinstance(r.get("revenue"), (int, float))), 2),
                               units_total=sum(r["qty"] for r in clean if isinstance(r.get("qty"), (int, float))))
            if age > max_age:
                rep["warnings"].append(f"data is {age} days old (last date {last}); results describe the past, "
                                       "not now — get a fresh export or say so in every answer")
            if months < 13:
                rep["info"]["seasonality"] = f"only {months} month(s): no seasonality conclusions"
        cur = {r.get("currency") for r in clean if r.get("currency")}
        if len(cur) > 1:
            rep["blocking"].append(f"mixed currencies {sorted(cur)} — convert or split before summing revenue")
    if kind == "stock":
        expired = [r["sku"] for r in clean if r.get("expiry_date") and r["expiry_date"] < today.isoformat()]
        if expired:
            rep["warnings"].append(f"expired stock lines: {expired[:10]}")
    rep["info"]["stamp"] = (f"[data: {path.name}, {rep['info'].get('first_date', '?')}–{rep['info'].get('last_date', '?')}, "
                            f"{len(rows)} rows, checked {today.isoformat()}]" if kind == "sales"
                            else f"[data: {path.name}, {len(rows)} rows, checked {today.isoformat()}]")
    seen, unique = set(), []
    for r, k in zip(clean, keyset):
        if k not in seen:
            seen.add(k)
            unique.append(r)
    if write_clean and not rep["blocking"]:
        cols = [c for c in schema["required"] + schema["optional"] if c in mapping]
        with open(write_clean, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows({c: r.get(c, "") for c in cols} for r in unique)
        rep["info"]["clean_file"] = str(write_clean)
    return rep, unique


def update_manifest(path: Path, rep):
    """One entry per file: what it is, period, rows, usable — so agents find data with one read, not a search."""
    try:
        m = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except ValueError:
        m = {}
    m.setdefault("_comment", "Written by data_check.py --manifest. Read this before searching for data.")
    files = m.setdefault("files", {})
    i = rep["info"]
    try:
        key = str(Path(rep["file"]).resolve().relative_to(path.resolve().parent.parent.parent))
    except ValueError:
        key = rep["file"]
    files[key] = {"kind": rep["kind"], "rows": i.get("rows"), "first_date": i.get("first_date"),
                  "last_date": i.get("last_date"), "usable": not rep["blocking"], "stamp": i.get("stamp"),
                  "clean_file": i.get("clean_file"), "warnings": len(rep["warnings"])}
    path.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--kind", required=True, choices=sorted(SCHEMAS))
    ap.add_argument("--map", type=Path)
    ap.add_argument("--max-age-days", type=int, default=35)
    ap.add_argument("--today")
    ap.add_argument("--write-clean", type=Path)
    ap.add_argument("--manifest", type=Path, help="record this file's check in a data manifest (JSON)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        override = json.loads(a.map.read_text()) if a.map else {}
        today = dt.date.fromisoformat(a.today) if a.today else None
        rep, _ = check(a.file, a.kind, override, a.max_age_days, today, a.write_clean)
    except (OSError, ValueError) as e:
        print(f"cannot read {a.file}: {e}", file=sys.stderr)
        return 2
    if a.manifest:
        update_manifest(a.manifest, rep)
    if a.json:
        print(json.dumps(rep, indent=1))
    else:
        i = rep["info"]
        print(f"{rep['file']} ({rep['kind']}): {i.get('rows', 0)} rows; mapping {i.get('mapping')}")
        for b in rep["blocking"]:
            print("BLOCK", b)
        for w in rep["warnings"]:
            print("WARN ", w)
        for k in ("first_date", "last_date", "data_age_days", "seasonality", "revenue_total", "stamp", "clean_file"):
            if k in i:
                print(f"INFO  {k}: {i[k]}")
        print("USABLE" if not rep["blocking"] else "NOT USABLE until the blocking problems are fixed")
    return 1 if rep["blocking"] else 0


if __name__ == "__main__":
    sys.exit(main())
