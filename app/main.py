from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings
from app.db import make_engine, make_session_factory
from app.routers import auth, transfers, wallets


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="fakepay-wallet", lifespan=lifespan)
    app.state.session_factory = make_session_factory(engine)
    app.state.jwt_secret = settings.jwt_secret.get_secret_value()
    app.include_router(auth.router)
    app.include_router(wallets.router)
    app.include_router(transfers.router)

    @app.get("/health")
    def health():
        try:
            with app.state.session_factory() as session:
                session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            raise HTTPException(503, "database unavailable") from None
        return {"status": "ok"}

    return app
