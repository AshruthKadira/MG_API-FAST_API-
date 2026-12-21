import logging
from contextlib import asynccontextmanager

from .app.modules.clarifications.worker import question_lifespan
from .app.modules.voice.worker import voice_lifespan
from .app.modules.voice.router import router as voice_router
from .app.modules.voice.project_lookup import router as voice_project_lookup_router

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .app.modules.audit.router import router as audit_router
from .app.modules.dashboard.router import router as dashboard_router
from .app.modules.ledger.router import router as ledger_router
from .app.modules.clarifications.router import router as clarifications_router
from .app.modules.files.router import router as files_router
from .app.modules.directories.router import router as directories_router

from .app.modules.health.router import router as health_router
from .app.modules.users.router import router as users_router
from .config import settings

from .routes import router
from .services.receipt_images import receipt_image_lifespan


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

@asynccontextmanager
async def lifespan(application):
    async with receipt_image_lifespan(application), question_lifespan(application), voice_lifespan(application):
        yield


app = FastAPI(
    lifespan=lifespan,
    title="MG Receipt OCR API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None,
)

if settings.cors_allowed_origins:
    if "*" in settings.cors_allowed_origins:
        raise ValueError("CORS_ALLOWED_ORIGINS requires explicit origins")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_allowed_origins),
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

app.include_router(health_router)
app.include_router(users_router)
app.include_router(directories_router)
app.include_router(audit_router)
app.include_router(dashboard_router)
app.include_router(ledger_router)
app.include_router(clarifications_router)
app.include_router(voice_router)
app.include_router(voice_project_lookup_router)
app.include_router(files_router)
app.include_router(router)
