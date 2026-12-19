from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def ok(data: Any = None, message: str | None = None, meta: Any = None, status_code: int = 200):
    payload: dict[str, Any] = {"status": True}
    if message is not None:
        payload["message"] = message
    payload["data"] = data
    if meta is not None:
        payload["meta"] = meta
    return JSONResponse(status_code=status_code, content=jsonable_encoder(payload))


def fail(message: str, status_code: int = 400, errors: Any = None):
    payload: dict[str, Any] = {"status": False, "message": message}
    if errors is not None:
        payload["errors"] = errors
    return JSONResponse(status_code=status_code, content=jsonable_encoder(payload))


def paginate(query, page: int, per_page: int):
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    last_page = max(1, (total + per_page - 1) // per_page)
    return {
        "current_page": page,
        "data": items,
        "first_page_url": f"?page=1",
        "from": ((page - 1) * per_page + 1) if total else None,
        "last_page": last_page,
        "last_page_url": f"?page={last_page}",
        "links": [],
        "next_page_url": f"?page={page + 1}" if page < last_page else None,
        "path": "",
        "per_page": per_page,
        "prev_page_url": f"?page={page - 1}" if page > 1 else None,
        "to": min(page * per_page, total) if total else None,
        "total": total,
    }
