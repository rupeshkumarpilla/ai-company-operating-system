# Ecommerce integration

**Status:** documented. A template here does **not** mean the integration is connected.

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
