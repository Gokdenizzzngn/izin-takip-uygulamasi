from fastapi import Depends, FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import check_secrets, get_settings
from app.db import get_db
from app.domain.errors import DomainError
from app.errors import domain_error_handler
from app.routers import admin, advance, auth, leave, team


async def _validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Keep the uniform {"detail": {"code", "message"}} shape (SPEC §8); field errors in "errors".
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": {
                "code": "validation_error",
                "message": "Gönderilen bilgiler geçersiz.",
                "errors": jsonable_encoder(exc.errors()),
            }
        },
    )


def create_app() -> FastAPI:
    check_secrets(get_settings())
    app = FastAPI(
        title="İzin Takip API",
        version="0.1.0",
        openapi_url="/api/openapi.json",
        docs_url="/api/docs",
    )
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(DomainError, domain_error_handler)
    for module in (auth, leave, advance, team, admin):
        app.include_router(module.router)

    @app.get("/api/health", tags=["health"])
    def health(db: Session = Depends(get_db)) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    return app


app = create_app()
