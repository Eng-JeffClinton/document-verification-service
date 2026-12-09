from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    api_keys,
    audit,
    auth,
    documents,
    health,
    institutions,
    integration,
    payments,
    staff,
    templates,
    verify,
    webhooks,
)
from app.core.config import settings

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite's default dev port, for later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(institutions.router)
app.include_router(staff.router)
app.include_router(templates.router)
app.include_router(documents.router)
app.include_router(verify.router)
app.include_router(audit.router)
app.include_router(payments.router)
app.include_router(api_keys.router)
app.include_router(webhooks.router)
app.include_router(integration.router)


@app.get("/")
def root():
    return {"service": settings.app_name, "status": "running"}