#!/usr/bin/env python3
"""Validate a company.json and render context files for skills (stdlib only).

Usage:
  company_config.py validate companies/<slug>/company.json
  company_config.py render   companies/<slug>/company.json --out <project>/.agents
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = {
    "company": ["name", "slug", "industry", "description", "stage"],
    "customers": ["segments"],
    "business_model": ["type", "revenue_streams", "channels"],
    "brand": ["positioning", "voice"],
    "markets": ["primary", "currency"],
    "integrations": ["available"],
    "constraints": ["min_gross_margin_pct"],
    "approvals": ["approvers", "always_require_approval_for"],
}
MANDATORY_GATES = {"send", "publish", "spend", "pay"}
CLASSES = {"template", "synthetic-example", "real-private"}


def is_in_repo(path):
    """True when the file lives inside this repository (real-private profiles must live outside it)."""
    p = Path(path).resolve()
    return p == ROOT or ROOT in p.parents


def validate(cfg, in_repo=True):
    errs = []
    for key in ["schema_version", "data_classification", "offering", "objectives", *REQUIRED]:
        if key not in cfg:
            errs.append(f"missing top-level key: {key}")
    for sect, fields in REQUIRED.items():
        for f in fields:
            if f not in cfg.get(sect, {}):
                errs.append(f"missing {sect}.{f}")
    if cfg.get("data_classification") not in CLASSES:
        errs.append(f"data_classification must be one of {sorted(CLASSES)}")
    if in_repo and cfg.get("data_classification") == "real-private":
        errs.append("real-private company data must not be stored in this repository")
    off = cfg.get("offering", {})
    if not (off.get("products") or off.get("services")):
        errs.append("offering needs products or services")
    for o in cfg.get("objectives", []):
        for f in ("id", "statement", "metric", "target", "deadline"):
            if f not in o:
                errs.append(f"objective missing {f}")
    gates = set(cfg.get("approvals", {}).get("always_require_approval_for", []))
    if not MANDATORY_GATES <= gates:
        errs.append(f"approvals must include {sorted(MANDATORY_GATES - gates)}")
    known = {p.name for p in (ROOT / "integrations").iterdir() if p.is_dir()}
    for i in cfg.get("integrations", {}).get("available", []):
        if i not in known:
            errs.append(f"unknown integration id: {i}")
    prof = cfg.get("os_profile")
    if prof is not None:
        depts = {x.name for x in (ROOT / "skills").iterdir() if x.is_dir()}
        names = {x.parent.name for x in (ROOT / "skills").glob("*/*/SKILL.md")}
        for dep in prof.get("departments", []):
            if dep not in depts:
                errs.append(f"os_profile: unknown department {dep}")
        for sk in prof.get("exclude_skills", []):
            if sk not in names:
                errs.append(f"os_profile: unknown skill {sk}")
            if sk in {"company-context", "company-memory", "company-orchestrator", "token-economy"}:
                errs.append(f"os_profile: {sk} is core and cannot be excluded")
    m = cfg.get("constraints", {}).get("min_gross_margin_pct")
    if not isinstance(m, (int, float)):
        errs.append("constraints.min_gross_margin_pct must be a number")
    return errs


def asm(d):
    """' (assumption)' when an object is marked "assumption": true."""
    return " (assumption)" if isinstance(d, dict) and d.get("assumption") is True else ""


def bullets(items, key=None):
    out = []
    for i in items or []:
        if not (key and isinstance(i, dict)):
            out.append(f"- {i}")
            continue
        line = f"- {i.get(key)}" + (f": {i['description']}" if i.get("description") else "") + asm(i)
        out.append(line)
        notes = i.get("notes")
        for n in (notes if isinstance(notes, list) else [notes] if notes else []):
            out.append(f"  - {n}")
        extra = {k: v for k, v in i.items() if k not in {key, "description", "notes", "assumption"}
                 and not k.startswith("_")}
        if extra:
            out.append(render_value(extra, 1))
    return "\n".join(out) or "- TBD"


# Fields the fixed sections above already show; everything else in a section goes under "Rules and notes".
SHOWN = {"company": {"name", "description", "industry", "stage"}, "brand": {"positioning", "voice"},
         "business_model": {"type", "revenue_streams", "channels"}, "offering": {"products", "services"},
         "customers": {"segments"}, "markets": {"primary", "currency"},
         "constraints": {"min_gross_margin_pct", "compliance", "operational"},
         "approvals": {"always_require_approval_for"}, "integrations": {"available"}}
NOT_FOR_AGENTS = {"schema_version", "data_classification", "os_profile", "objectives", "competitors"}
MARKETING_SECTIONS = ("company", "brand", "offering", "customers", "business_model")


def render_value(v, depth=0):
    """Nested bullets for any JSON value; keys starting with '_' are comments and are skipped."""
    pad = "  " * depth
    if isinstance(v, dict):
        lines = []
        for k, x in v.items():
            if k.startswith("_") or k == "assumption" or x in (None, "", [], {}):
                continue
            label = k.replace("_", " ")
            if isinstance(x, (dict, list)):
                lines.append(f"{pad}- {label}{asm(x)}:")
                lines.append(render_value(x, depth + 1))
            else:
                lines.append(f"{pad}- {label}: {x}")
        return "\n".join(l for l in lines if l)
    if isinstance(v, list):
        return "\n".join(render_value(x, depth) if isinstance(x, (dict, list)) else f"{pad}- {x}" for x in v)
    return f"{pad}- {v}"


def rules_and_notes(cfg, sections):
    """Every key not shown elsewhere, grouped by section, so agents see all of a company's rules."""
    parts = []
    for sect in sections:
        if sect.startswith("_"):
            continue
        val = cfg.get(sect)
        if isinstance(val, dict):
            rest = {k: x for k, x in val.items() if k not in SHOWN.get(sect, set()) and not k.startswith("_")
                    and k != "assumption"}
        elif sect not in SHOWN and val not in (None, "", [], {}):
            rest = val
        else:
            rest = None
        body = render_value(rest).strip() if rest else ""
        if body:
            parts.append(f"### {sect.replace('_', ' ').capitalize()}{asm(val)}\n{body}")
    return ("\n## Rules and notes\n" + "\n\n".join(parts) + "\n") if parts else ""


def render(cfg, out_dir: Path):
    c, b, bm = cfg["company"], cfg["brand"], cfg["business_model"]
    note = "\n> Values marked (assumption) or TBD must be confirmed before external use.\n"
    pm = f"""# Product marketing context — {c['name']}
<!-- Generated by ai-company-operating-system/scripts/company_config.py from company.json. Edit the JSON, not this file. -->
{note}
## Company
{c['description']}{asm(c)}
Industry: {c['industry']} · Stage: {c['stage']}

## Products and services
{bullets(cfg['offering'].get('products'), 'name')}
{bullets(cfg['offering'].get('services'), 'name') if cfg['offering'].get('services') else ''}

## Target customers
{bullets(cfg['customers']['segments'], 'name')}

## Positioning and voice
Positioning: {b['positioning']}{asm(b)}
Voice: {', '.join(b['voice'])}

## Business model
{bm['type']} — revenue: {', '.join(bm['revenue_streams'])}; channels: {', '.join(bm['channels'])}{asm(bm)}

## Competitors
{bullets(cfg.get('competitors'), 'name') if cfg.get('competitors') else '- TBD (run the competitor-research workflow)'}
""" + rules_and_notes(cfg, MARKETING_SECTIONS)
    brief = f"""# Company brief — {c['name']}
{note}
## Objectives
""" + "\n".join(f"- {o['statement']} — {o['metric']} → {o['target']} by {o['deadline']}" for o in cfg["objectives"]) + f"""

## Markets
Primary: {', '.join(cfg['markets']['primary'])} · Currency: {cfg['markets']['currency']}

## Constraints
- Minimum gross margin: {cfg['constraints']['min_gross_margin_pct']} %{asm(cfg['constraints'])}
""" + "\n".join(f"- {x}" for x in cfg["constraints"].get("compliance", []) + cfg["constraints"].get("operational", [])) + f"""

## Approval required before
{', '.join(cfg['approvals']['always_require_approval_for'])}

## Integrations declared available
{', '.join(cfg['integrations']['available']) or 'none'} (declared, not verified as connected)
""" + rules_and_notes(cfg, [k for k in cfg if k not in MARKETING_SECTIONS and k not in NOT_FOR_AGENTS])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "product-marketing.md").write_text(pm)
    (out_dir / "company-brief.md").write_text(brief)
    return [out_dir / "product-marketing.md", out_dir / "company-brief.md"]


def main(argv):
    if len(argv) < 2 or argv[0] not in {"validate", "render"}:
        print(__doc__)
        return 2
    path = Path(argv[1]).resolve()
    cfg = json.loads(path.read_text())
    errs = validate(cfg, in_repo=is_in_repo(path))
    if errs:
        print("INVALID:\n  " + "\n  ".join(errs))
        return 1
    if argv[0] == "validate":
        print("valid")
        return 0
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path(".agents")
    for p in render(cfg, out):
        print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
