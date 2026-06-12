from __future__ import annotations

from typing import Any


def ok(data: Any = None, message: str = "ok") -> dict[str, Any]:
    return {"success": True, "message": message, "data": data}


def fail(message: str, code: int = 400) -> dict[str, Any]:
    return {"success": False, "message": message, "code": code}
