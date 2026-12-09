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

# Every backend endpoint lives under /api — this keeps the whole un-prefixed
# path space (/verify, /admin, etc.) free for the frontend's own routes of
# the same name without colliding with the API's resource paths. See
# PROGRESS.md's Phase 10 notes for the bug this fixes.
api_prefix = "/api"
app.include_router(health.router, prefix=api_prefix)
app.include_router(auth.router, prefix=api_prefix)
app.include_router(institutions.router, prefix=api_prefix)
app.include_router(staff.router, prefix=api_prefix)
app.include_router(templates.router, prefix=api_prefix)
app.include_router(documents.router, prefix=api_prefix)
app.include_router(verify.router, prefix=api_prefix)
app.include_router(audit.router, prefix=api_prefix)
app.include_router(payments.router, prefix=api_prefix)
app.include_router(api_keys.router, prefix=api_prefix)
app.include_router(webhooks.router, prefix=api_prefix)
app.include_router(integration.router, prefix=api_prefix)


@app.get("/")
def root():
    return {"service": settings.app_name, "status": "running"}