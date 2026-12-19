from fastapi.testclient import TestClient


def test_cors_preflight_headers(client):
    res = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    # Starlette CORSMiddleware returns 200 for preflight
    assert res.status_code in (200, 400)
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_preflight_kategori(client):
    res = client.options(
        "/api/kategori",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_actual_kategori_response(client):
    res = client.get("/api/kategori", headers={"Origin": "http://localhost:5173"})
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_headers_present_on_unhandled_exception():
    # Build isolated app with broken DB dependency to force unhandled exception.
    import os
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.base import Base
    from app.db.session import get_db
    from app.main import create_app
    from app import models  # noqa

    os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
    os.environ["SECRET_KEY"] = "test-secret-key-long-enough-1234567890"
    os.environ["CORS_ALLOWED_ORIGINS"] = "https://bizponsel.pages.dev"
    os.environ["STORAGE_PROVIDER"] = "mock"
    from app.core.config import get_settings
    get_settings.cache_clear()

    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)
    app = create_app()

    def _override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override
    c = TestClient(app, raise_server_exceptions=False)
    db = Session()
    db.execute(__import__("sqlalchemy").text("DROP TABLE kategori"))
    db.commit()
    db.close()

    res = c.get("/api/kategori", headers={"Origin": "https://bizponsel.pages.dev"})
    assert res.status_code == 500
    assert res.headers.get("access-control-allow-origin") == "https://bizponsel.pages.dev"
