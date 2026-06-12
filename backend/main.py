from __future__ import annotations

import uvicorn

from app.main import app


if __name__ == "__main__":
    # 一键启动后端：python main.py
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
