from app.core.config import Settings


def test_cors_origins_parsing():
    s = Settings(CORS_ALLOWED_ORIGINS="http://a.com, http://b.com ,")
    assert s.cors_origins_list == ["http://a.com", "http://b.com"]


def test_default_app_name():
    s = Settings()
    assert "Catalog" in s.app_name
