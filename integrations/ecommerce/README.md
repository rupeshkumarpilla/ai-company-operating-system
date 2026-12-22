# Ecommerce integration

**Status:** tested-mock (Shopify-shaped orders -> sales rows via integrations/ecommerce/adapter.py, checked end to end against synthetic data in integrations/ecommerce/mock; no live store connection tested). A template here does **not** mean the integration is connected.

## Purpose
Orders, products and customers from the online store.

## Supported capabilities
- read orders/products
- sales exports
- draft product copy

## Required permissions
- Read: orders (aggregated), products
- Write: product/price updates (approval) — **every write requires human approval**

## Authentication
Store admin API token with read scopes (env). Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Shopify Admin API | api | proprietary | official | https://shopify.dev/docs/api/admin-graphql |  |
| WooCommerce REST API | api | GPL (WooCommerce core) | official | https://woocommerce.github.io/woocommerce-rest-api-docs/ |  |

## Setup
1. Create a custom app with read scopes only
2. Export orders to CSV for sales-performance-analysis

## Security considerations
- Price and product changes require approval
- Customer PII stays in the store; analyse aggregates

## Paid requirements
platform subscription

## Risk level
high — see `docs/permissions/permission-model.md`.

## Adapter (read-only)
`python3 integrations/ecommerce/adapter.py orders.json --csv sales.csv`

Shopify Admin API orders JSON (`status=any`, a date range). Leaves out test and cancelled orders; revenue is net of line discounts and refunds; dates are the order's local date; no customer fields are copied. Then run `data-intake` on `sales.csv` before analysis.
Tests: `tests/test_adapters.py` (synthetic mock in `mock/`).
