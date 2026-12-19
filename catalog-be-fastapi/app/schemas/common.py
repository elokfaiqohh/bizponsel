from typing import Any

from pydantic import BaseModel


class StatusResponse(BaseModel):
    status: bool = True
    message: str | None = None
    data: Any = None
