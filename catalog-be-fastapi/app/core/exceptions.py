from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _format_validation_errors(exc: RequestValidationError) -> dict:
    errors: dict[str, list[str]] = {}
    for err in exc.errors():
        loc = err.get("loc", [])
        # drop leading 'body'/'query'/'path' for cleaner keys
        parts = [str(p) for p in loc if p not in ("body", "query", "path")]
        key = ".".join(parts) if parts else "non_field"
        errors.setdefault(key, []).append(err.get("msg", "Invalid value"))
    return errors


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "status": False,
                "message": "Validation error",
                "errors": _format_validation_errors(exc),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        # Preserve detail when it's already a dict with our shape; otherwise wrap.
        detail = exc.detail
        if isinstance(detail, dict) and "status" in detail:
            return JSONResponse(status_code=exc.status_code, content=detail)
        message = detail if isinstance(detail, str) else "Request error"
        return JSONResponse(
            status_code=exc.status_code,
            content={"status": False, "message": message},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        # Do not leak internals; logging handled by uvicorn/app logger.
        return JSONResponse(
            status_code=500,
            content={"status": False, "message": "Internal server error"},
        )
