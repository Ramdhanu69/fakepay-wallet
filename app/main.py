from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Settings
from app.db import make_engine, make_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="fakepay-wallet", lifespan=lifespan)
    app.state.session_factory = make_session_factory(engine)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
