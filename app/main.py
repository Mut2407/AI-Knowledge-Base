from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes import auth, documents
from app.core.logging import configure_logging
from app.database.session import get_db


def create_app() -> FastAPI:
    configure_logging()
    application = FastAPI(title="DocuMind API", version="0.1.0")
    application.include_router(auth.router)
    application.include_router(documents.router)

    @application.get("/health", tags=["Operations"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready", tags=["Operations"])
    def ready(db: Session = Depends(get_db)) -> dict[str, str]:
        try:
            db.execute(text("SELECT 1"))
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database chưa sẵn sàng.",
            ) from exc
        return {"status": "ready"}

    return application


app = create_app()