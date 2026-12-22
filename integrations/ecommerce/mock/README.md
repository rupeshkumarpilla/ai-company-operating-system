# Ecommerce mock

Synthetic, Shopify-shaped orders (`orders.json`) and a read-only client (`mock_client.py`) for offline tests.
Not HONEISH data and not a connection to any store. The orders cover the cases the adapter must handle:
a test order, a cancelled order, a line discount, a partial refund, a fully refunded line, a missing SKU
and a late-evening local date.
