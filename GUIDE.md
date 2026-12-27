# Guide to every changed and new file

## How one sale flows through the system
1. A customer pays in your WooCommerce shop.
2. WooCommerce sends a signed message (webhook) to `routers/webhook.py`.
3. The message is saved first, then queued in Redis.
4. A Celery worker (`tasks/webhook_tasks.py`) deducts stock in one database transaction.
5. The same transaction writes an "outbox" row: "tell the shop the new number".
6. A second task (`tasks/stock_sync_tasks.py`) sends it, retrying if the shop is down.

## Words you need
- **Router:** maps a URL to a Python function.
- **Service:** the business rules. Routers call services.
- **Repository:** database queries.
- **Model:** a database table written as a class. **Schema:** the shape of the JSON.
- **Migration:** a versioned script that changes the database structure.
- **Transaction:** changes that all happen or none do.
- **Idempotent:** running it twice has the same effect as once.

## Login and permissions (new)
**backend/app/core/security.py.** Passwords are never stored. `scrypt` turns a password plus a
random salt into a slow-to-guess hash. A login token is the user ID encrypted with Fernet,
rejected after `TOKEN_HOURS`. Limit: one token cannot be revoked early, except by
deactivating the user.

**backend/app/api/deps.py.** `require_member` runs before every organization URL: is the token
valid, does this user belong to this organization, may their role write? Strangers get 404 so
they can't discover which IDs exist. This is called multi-tenant isolation.

**backend/app/routers/auth.py.** Register (creates user, organization, owner membership),
login, and "me".

**backend/app/main.py.** The entry point. It lists which routers are public and attaches
`require_member` to the rest, so you can't forget it on one route. It also turns duplicate-value
database errors into a readable 409.

**scripts/add_owner.py.** If you already had data before logins existed, this gives your new
account ownership of it.

## Stock rules
**tasks/webhook_tasks.py.** `apply_order` compares an order's status with what was already done:
paid statuses deduct once, cancelled/refunded statuses return the goods, unpaid ones do nothing.
It locks the store connection so two workers can't process the same order together. Unmapped
items are skipped and noted on the event, so they don't block the rest of the order.
`dispatch_stuck_webhooks_task` re-queues saved messages that never reached the queue.

**services/inventory_service.py.** Added the two missing read functions and
`return_stock_in_transaction`. `with_for_update()` locks a row so two sales can't both take the
last unit.

**tasks/stock_sync_tasks.py.** The outbox pattern. The retry count is now written after the
rollback (before, the rollback erased it), and a row is marked failed after 6 attempts.

**core/celery_app.py.** The timetable: which task runs how often.

## Fixes to the rest of the backend
- **Three migration files** (`6cd02...`, `f1871...`, `0cc48...`): each added something an earlier
  step had already added, so a new database could not be built.
- **repositories/woocommerce_repository.py:** two functions that were imported but missing.
- **repositories/dashboard_repository.py:** "issued" counted `issue`, but sales are saved as `sale`.
- **services/product_service.py, schemas/product.py:** a product without a category crashed; now
  it goes into "General". Another organization's brand or category is rejected.
- **services/warehouse_service.py:** wrong constraint name for duplicate codes.
- **services/woocommerce_sync_service.py:** in production, store URLs must be public HTTPS, so
  nobody can make your server call internal machines (an attack called SSRF).
- **services/reconciliation_service.py:** one product without managed stock stopped the whole check.
- **integrations/woocommerce_client.py:** used a variable that didn't exist.
- **routers/woocommerce.py, schemas/woocommerce.py:** the webhook secret was never shown, so
  webhooks could not be set up.
- **routers/webhook.py:** answers WooCommerce's unsigned test ping.
- **routers/inventory.py, schemas/inventory.py:** you can now set minimum stock.
- **routers/product.py:** lists 100 products by default instead of 20.
- **core/config.py, .env.example:** new settings; the real-looking key is gone.

## AI assistant
**services/assistant_service.py.** It collects a small snapshot (up to 150 stock rows, low ones
first, and open purchase orders) and sends it with your question to the model. This is
"context injection". The model gets no database access and no tools, so it cannot change stock.
With no model configured, it lists low stock by rule. If you use a hosted model, your product
names and quantities are sent to that provider.

**routers/assistant.py.** The `/assistant/chat` endpoint.

## Web app
- **src/auth.ts:** stores the session in the browser's localStorage. Simple, but a script
  injection bug could read it; httpOnly cookies are the stronger option.
- **src/api/client.ts:** adds the token to every request and signs you out when it expires.
- **src/hooks/useOrganization.ts:** takes the organization from your login, not an `.env` value.
- **src/main.tsx:** shows the login screen or the app.
- **src/pages/Login.tsx:** sign in and register.
- **src/pages/AIAssistant.tsx:** the chat screen. `dir="auto"` makes Persian read right to left.
- **src/pages/Dashboard.tsx:** shows product names and a striped bar of stock against minimum.
- **src/pages/Integrations.tsx:** shows the webhook address and secret once.
- **src/index.css:** the theme. Overriding Tailwind's blue restyles the pages you already had.
- **src/components/Sidebar.tsx, src/layouts/AppLayout.tsx:** new frame; dead buttons removed.

## Console tool (extension/)
- **pyproject.toml:** makes `pip install` create the `wos` command.
- **wos/api.py:** signs in, saves the token in `~/.wos.json`, calls your API.
- **wos/channels.py:** one class per marketplace with `listings()` and `set_stock()`. To add
  Basalam or Torob, write another class. `plan()` decides what differs.
- **wos/cli.py:** the commands (built with `argparse`).

Settings for marketplaces are environment variables: `DIGIKALA_TOKEN`; `SNAPPSHOP_TOKEN`,
`SNAPPSHOP_SELLER_ID`, `SNAPPSHOP_UNIQUE_CODE`. Matching is by SKU: Digikala's `supplier_code`,
Snapp Shop's `sku`, must equal your SKU.

## Tests and docs
**backend/tests/test_app.py** checks isolation, stock rules, order deduct/restore and the
assistant. **README.md** and **docs/dashboard.png** are what a recruiter sees first.

## Not done yet (say so if asked)
- Sales on Digikala and Snapp Shop are not imported. `push` overwrites their stock, so record
  those sales with `wos issue` first, or you may sell goods you no longer have.
- Variable WooCommerce products are not imported, so their sales are skipped.
- Partial refunds and edits to an already deducted order are not applied.
- No login rate limiting. Add it before putting this on the public internet.

## Interview questions to practise
1. How do you stop two sales taking the last item?
2. What happens if WooCommerce sends the same webhook twice?
3. Why an outbox instead of calling the shop directly?
4. How is one customer's data kept from another?
