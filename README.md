# SmartPurchase

**A price comparison platform for shoppers in Bangladesh.**

SmartPurchase collects live prices from multiple retailers, groups identical products, and ranks each offer by its total cost, including shipping and estimated import duty where they apply.

[Live website](https://smart-purchase-i9bx.onrender.com) · [Deployment guide](docs/DEPLOYMENT.md) · [Report a problem](https://smart-purchase-i9bx.onrender.com/contact)

## Overview

The same product often sells at different prices across retailers, and the listed price is not always the final cost. SmartPurchase brings these offers into one view, so shoppers can compare them and then buy directly from the retailer.

The platform displays only prices obtained from retailers. If a retailer is not connected or does not respond, the interface says so.

## Features

- **Cross-store comparison:** matches products by model number, storage and variant, then highlights the lowest total cost.
- **Total cost calculation:** adds shipping and estimated import duty, and states when a retailer does not publish its delivery charge.
- **Price history and alerts:** records price changes and notifies users when a target price is reached or an item returns to stock.
- **Search in plain language:** understands queries such as "earbuds under 5000 in Chattogram".
- **SmartBot assistant:** answers product questions using the platform's own search results, with optional language model support.
- **User accounts:** saved products, saved comparisons, purchase history and personal settings.
- **Multiple currencies and languages:** currency conversion, an English interface, and Bangla for menus and main headings.

## Technology

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, React 19, Tailwind CSS 4 |
| Backend | Python 3.13, FastAPI, SQLAlchemy, Alembic |
| Data | PostgreSQL, Redis |
| Automation | GitHub Actions |
| Hosting | Render |

## Architecture

```mermaid
flowchart LR
    User[Browser] --> Web[Next.js frontend]
    Web --> API[FastAPI backend]
    API --> DB[(PostgreSQL)]
    API --> Cache[(Redis)]
    API --> Stores[Retailer pages and APIs]
    Jobs[GitHub Actions] -->|every 30 minutes| API
    API --> Notify[In-app and email alerts]
```

PostgreSQL stores products, price history, accounts and alerts. Redis holds cached responses, rate limits and job locks. A scheduled job refreshes prices and evaluates active alerts.

## Getting started

### Prerequisites

- Python 3.13
- Node.js 22 or later
- Docker (optional, for local PostgreSQL and Redis)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # Windows: copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`, with interactive documentation at `/docs`. By default it uses a local file database. To use PostgreSQL and Redis, run `docker compose up -d` from the project root, set `DATABASE_URL` and `REDIS_URL` in `backend/.env`, then run the migration again.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env.local       # Windows: copy .env.example .env.local
npm run dev
```

The website runs at `http://localhost:3000`.

### Useful commands

Run these from `backend` with the virtual environment active.

| Command | Purpose |
|---|---|
| `python -m app.check_stores "redmi phone"` | Check which retailers respond to a search |
| `python -m app.worker once` | Run one price update |
| `python -m pytest` | Run the backend tests |

## Configuration

Settings are read from environment variables. Every option is described in [`backend/.env.example`](backend/.env.example).

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `REDIS_URL` | Database and cache connections |
| `SECRET_KEY` | Signs user sessions |
| `CORS_ORIGINS`, `FRONTEND_URL` | Address of the website |
| `CRON_SECRET` | Authorizes scheduled price updates |
| `NEXT_PUBLIC_API_URL` | Address of the API, set in the frontend |

Do not commit `.env` files or credentials to the repository.

## Data sources

| Retailer | Status |
|---|---|
| Star Tech, Apple Gadgets, Gadget & Gear, TechLand, Skyland | Supported by default |

### Responsible data collection

- Respects each retailer's `robots.txt` and does not use retailers' internal search pages.
- Identifies itself as `SmartPurchaseBot` and reads at most one page per second.
- Pauses requests when a retailer refuses access, and does not attempt to bypass restrictions.
- Links shoppers to the retailer's own product page.

## Project structure

```text
backend/
  app/stores/       Retailer connectors
  app/routers/      API endpoints
  app/catalog.py    Search, product matching, cost and ranking
  app/jobs.py       Price updates and alerts
  alembic/          Database migrations
  tests/            Automated tests
frontend/
  app/              Pages
  components/       Shared interface components
  lib/              API client, formatting and translations
```

## Quality assurance

GitHub Actions runs the backend test suite and builds the frontend on every push and pull request.

## Roadmap

- Additional categories: analog watches, routers and home appliances
- Full Bangla interface and Bangla search
- Price guidance based on recorded history
- Reporting tool for incorrect prices

## Disclaimer

SmartPurchase does not sell products or process payments. Prices, availability and import duty estimates may change; confirm the details with the retailer before purchasing. Product names and trademarks belong to their respective owners.
