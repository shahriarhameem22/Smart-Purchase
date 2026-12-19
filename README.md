# SmartPurchase

Compares live product prices and shows the total cost: price + shipping + import duty.
Team Triple Nested, CSE 242, East Delta University.

| Part | Built with | Folder | Runs on |
|---|---|---|---|
| Website | Next.js, React, Tailwind CSS | `frontend` | Vercel |
| API and jobs | FastAPI (Python) | `backend` | Render |
| Data | PostgreSQL, Redis | | Render |

## 1. Run it on your computer

Install [Python 3.13](https://www.python.org/downloads/) (tick **Add to PATH**) and [Node.js 22 or newer](https://nodejs.org).
Open this folder in VS Code and open two terminals (**Terminal > New Terminal**).

**Terminal 1, the backend (Windows):**

```
cd backend
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m uvicorn app.main:app --reload
```

On Mac or Linux use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

**Terminal 2, the website:**

```
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open http://localhost:3000. The API's own page is http://localhost:8000/docs.

This uses a simple local file database, so you don't need PostgreSQL yet. To use PostgreSQL and Redis locally, install Docker Desktop,
run `docker compose up -d`, put the two addresses from `.env.example` into `backend/.env`, then run the `alembic` line again.

**Check the live stores** (in the `backend` folder). Do this first, before you deploy:

```
.venv\Scripts\python -m app.check_stores "redmi phone"
```

**Fill the home page with deals** by running one price update:  `.venv\Scripts\python -m app.worker once`

## 2. Put the code on GitHub

1. Create an empty repository on https://github.com/new. Don't add a README there.
2. In a terminal in this folder (the one with `render.yaml`):

```
git init
git add .
git commit -m "SmartPurchase"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/smartpurchase.git
git push -u origin main
```

Check on GitHub that there is **no** `.env` file. Passwords and keys belong in Render and Vercel, never in GitHub.

## 3. Backend on Render

1. Sign in at https://dashboard.render.com with GitHub.
2. **New > Blueprint**, choose your repository. Render reads `render.yaml` and creates the API, PostgreSQL and Redis.
3. It asks for `FRONTEND_URL` and `CORS_ORIGINS`. You don't have the website address yet, so enter `http://localhost:3000` for both.
4. Press **Deploy Blueprint** and wait until `smartpurchase-api` is **Live**.
5. Copy its address, such as `https://smartpurchase-api-xxxx.onrender.com`. Open it with `/api/health` at the end. You should see `"ok": true`.

## 4. Website on Vercel

1. Sign in at https://vercel.com with GitHub. **Add New > Project**, import the repository.
2. Set **Root Directory** to `frontend`.
3. Under **Environment Variables** add `NEXT_PUBLIC_API_URL` = your Render address, without a `/` at the end.
4. Press **Deploy** and copy the website address.
5. Back in Render: **smartpurchase-api > Environment**. Set `FRONTEND_URL` and `CORS_ORIGINS` to the website address
   (with `https://`, without a `/` at the end) and save. Render restarts the API.

If you change `NEXT_PUBLIC_API_URL` later, redeploy on Vercel. It is built into the website.

## 5. Automatic price updates and alerts

**Free way (GitHub Actions).** Render has no free background workers, so GitHub starts the job every 30 minutes:

1. In Render, open **smartpurchase-api > Environment** and copy the value of `CRON_SECRET`.
2. In GitHub: **Settings > Secrets and variables > Actions > New repository secret**. Add `API_URL` (your Render address) and `CRON_SECRET`.
3. **Actions > Update prices > Run workflow** to try it. After a minute, deals appear on the home page.

GitHub may start the job a few minutes late, and it pauses schedules in a public repository after 60 days without activity.

**Paid way (a real worker).** When creating the Blueprint, set **Blueprint Path** to `render.worker.yaml`. This adds an always-on worker and
a paid database. Look at the cost Render shows before you confirm. Then delete `.github/workflows/update-prices.yml`.

## 6. Connect more stores

| Store | Status | What you need |
|---|---|---|
| Star Tech, Apple Gadgets, Gadget & Gear, TechLand, Skyland | On | Nothing. We read the category pages their robots.txt allows. Switch some off with `DISABLED_STORES`. |
| eBay | Add keys | Account at https://developer.ebay.com, then production approval for the Browse API. `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` |
| AliExpress | Add keys | Affiliate account, then an app at https://openservice.aliexpress.com. `ALIEXPRESS_APP_KEY`, `ALIEXPRESS_APP_SECRET`, `ALIEXPRESS_TRACKING_ID` |
| Amazon | Add keys | Amazon Associates account with 10 qualifying sales in 30 days. `AMAZON_CREDENTIAL_ID`, `AMAZON_CREDENTIAL_SECRET`, `AMAZON_PARTNER_TAG` |
| Daraz | Add a feed | Daraz has no public product API and its robots.txt forbids automated search. Ask Daraz (affiliate team) for a product feed, then set `DARAZ_FEED_URL`. |
| Any WooCommerce shop | Add address | Ask the shop first, then set `WOOCOMMERCE_STORES`. The format is in `backend/.env.example`. |

Add them in Render under **smartpurchase-api > Environment**. The website shows which stores are live and why the others are not.
A total leaves out shipping when a store doesn't give it, and says so.

The eBay, AliExpress and Amazon connectors follow the official documents but were not tried with real keys. After adding a key, run `app.check_stores`.

**Email alerts:** make an account at https://www.brevo.com, verify a sender address, then set `BREVO_API_KEY` and `EMAIL_FROM`.

**LLM chatbot:** the built-in assistant needs no key. To use a model, set `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` for any service with an
OpenAI-style API that supports tool calling. It can only get prices through our own search.

## Good to know about the free plan

- The API sleeps after 15 minutes without visitors. The next visit takes about a minute. Open the site before a presentation.
- Render's free PostgreSQL **expires 30 days after you create it** and is deleted 14 days later. Plan your presentation date, or upgrade.

## If something goes wrong

| Problem | Fix |
|---|---|
| "We can't reach the server" | Check `NEXT_PUBLIC_API_URL` in Vercel (then redeploy) and `CORS_ORIGINS` in Render. Both need the exact address, no `/` at the end. |
| "Not answering: (a shop)" | The shop may be refusing visits from Render. We stop for 30 minutes and don't work around it. Try `app.check_stores` on your own computer to compare. If it stays blocked, ask the shop for permission or use another store. |
| A store shows 0 products | Use the product type with the brand, such as "jbl earbuds". We do not use the shops' own search, so we look in the matching category. |
| Home page has no deals | Run the update (step 5). |
| Build fails on Render | Open the log and check that `rootDir` is `backend`. |

## How it works

```
Browser -> Next.js (Vercel) -> FastAPI (Render) -> stores' APIs and allowed pages
                                  |-> PostgreSQL: products, price history, accounts, alerts
                                  |-> Redis: recent answers, exchange rates, rate limits, job lock
GitHub Actions or worker -> refresh prices -> check alerts -> bell and email
```

- `backend/app/stores/shops.py` the Bangladeshi shops. To add one, check its robots.txt, then add a class at the bottom.
- `backend/app/stores/apis.py` eBay, AliExpress, Amazon, Daraz feed and WooCommerce.
- `backend/app/catalog.py` search, saving, total cost, ranking, matching the same product.
- `backend/app/jobs.py` price updates and alerts. `backend/app/chat.py` the assistant.
- `frontend/app/` one folder per page. `frontend/components/` shared parts.

Tests: in `backend`, `pip install -r requirements-dev.txt`, then `python -m pytest`.
After changing `models.py`: `alembic revision --autogenerate -m "what changed"`, then `alembic upgrade head`.
