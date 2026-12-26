import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings
from app.db import make_engine, make_session_factory
from app.routers import auth, transfers, wallets
from app.schemas import ErrorOut


def invalid_request(request: Request, error: RequestValidationError) -> Response:
    # FastAPI also echoes the rejected input. That can be a password, and it fails with a 500
    # when the input is NaN or half of a surrogate pair, which cannot be encoded again.
    detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    return Response(json.dumps({"detail": detail}), 422, media_type="application/json")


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
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.include_router(auth.router)
    app.include_router(wallets.router)
    app.include_router(transfers.router)

    @app.get(
        "/health",
        tags=["health"],
        summary="Check the API and its database",
        responses={503: {"model": ErrorOut, "description": "Database unavailable"}},
    )
    def health():
        try:
            with app.state.session_factory() as session:
                session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            raise HTTPException(503, "database unavailable") from None
        return {"status": "ok"}

    return app
