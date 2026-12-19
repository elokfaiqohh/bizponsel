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
