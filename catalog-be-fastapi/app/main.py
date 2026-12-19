import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.routers.auth import router as auth_router
from app.routers.catalog import router as catalog_router
from app.routers.health import router as health_router
from app.routers.favorit import router as favorit_router
from app.routers.kontak import router as kontak_router
from app.routers.admin_crud import router as admin_crud_router
from app.routers.admin_more import router as admin_more_router
from app.routers.settings_users_upload import router as settings_users_upload_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("catalog-bisponsel")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0-phase1",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(catalog_router)
    app.include_router(favorit_router)
    app.include_router(kontak_router)
    app.include_router(admin_crud_router)
    app.include_router(admin_more_router)
    app.include_router(settings_users_upload_router)

    # Dev/local helper only. Staging/production must use object storage public URLs.
    if settings.app_env == "local":
        storage_dir = Path("storage/uploads")
        storage_dir.mkdir(parents=True, exist_ok=True)
        app.mount("/storage", StaticFiles(directory=str(storage_dir)), name="storage")

    @app.get("/", include_in_schema=False)
    def root():
        return {"status": True, "message": "Catalog BizPonsel FastAPI is running", "docs": "/docs"}

    logger.info("Application initialized (env=%s)", settings.app_env)
    return app


app = create_app()
