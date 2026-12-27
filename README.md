# WarehouseOS

Multi-tenant inventory management with WooCommerce sync, a read-only AI assistant and a
console tool for marketplace sellers.

![Dashboard](docs/dashboard.png)

**Stack:** FastAPI, PostgreSQL, SQLAlchemy, Alembic, Celery, Redis, React, TypeScript, Tailwind.

## Features
- Multiple warehouses, transfers, purchase orders, full movement history
- Row-locked stock updates, so concurrent sales cannot oversell internal stock
- Signed, idempotent WooCommerce webhooks; cancellations return stock
- Outbox pattern for pushing stock back to WooCommerce with retries
- Role-based access per organization
- AI assistant for any OpenAI-compatible model, with a rule-based fallback
- `wos` command line tool, with preview-first stock push for Digikala and Snapp Shop
  (tested against stand-in servers, not yet against live seller accounts)

## Run it
Needs Python 3.10+, Node 20.19+, PostgreSQL and Redis.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # set DATABASE_URL and ENCRYPTION_KEY
alembic upgrade head
uvicorn backend.app.main:app --reload
```

Worker and scheduler (Linux/macOS):

```bash
celery -A backend.app.core.celery_app.celery_app worker -B -l info
```

On Windows run two terminals:

```bash
celery -A backend.app.core.celery_app.celery_app worker --pool=solo -l info
celery -A backend.app.core.celery_app.celery_app beat -l info
```

Web app: `cd frontend && npm install && npm run dev`, then open http://localhost:5173.

## Console tool
```bash
pip install ./extension
wos login you@example.com
wos low
wos receive SKU 5 -w WAREHOUSE_CODE
wos push digikala -w WAREHOUSE_CODE          # preview
wos push digikala -w WAREHOUSE_CODE --apply  # write
```

## Tests
Point `DATABASE_URL` at a throwaway migrated database, then `pytest backend/tests/test_app.py`.
