from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import health, learn, practice
from app.config import get_settings

MAX_BODY_BYTES = 16_384  # requests are tiny; this stops large ones filling the free instance


def create_app() -> FastAPI:
    app = FastAPI(title="JLPT Sensei API", version=__version__, max_body_size=MAX_BODY_BYTES)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Device-Id"],
    )
    for module in (health, learn, practice):
        app.include_router(module.router)
    return app


app = create_app()
