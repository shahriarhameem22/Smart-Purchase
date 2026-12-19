"""SmartPurchase API. Start it with:  uvicorn app.main:app --reload"""
import logging
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .routers import account, public

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
settings = get_settings()
if os.getenv("RENDER") and (len(settings.secret_key) < 32 or settings.secret_key.startswith(("dev-only", "change-me"))):
    raise RuntimeError("Set SECRET_KEY to a long random text before going online.")

app = FastAPI(title="SmartPurchase API", description="Live price comparison with total cost.", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_methods=["*"], allow_headers=["*"], max_age=3600)
app.include_router(public.router, prefix="/api")
app.include_router(account.router, prefix="/api")


@app.exception_handler(RequestValidationError)
def readable_error(request: Request, error: RequestValidationError):
    first = error.errors()[0]
    field = str(first["loc"][-1]).replace("_", " ")
    return JSONResponse({"detail": f"Please check the {field}: {first['msg']}"}, status_code=422)


@app.get("/", include_in_schema=False)
def home():
    return {"name": "SmartPurchase API", "docs": "/docs", "health": "/api/health"}
