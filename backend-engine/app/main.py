from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.notification.router import router as notification_router


app = FastAPI(
    title="Backend Engine",
    description="Backend engineering practice application",
    version="1.0.0",
)


app.include_router(notification_router)


@app.get("/")
def root():
    return {
        "message": "Backend Engine is running."
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }


@app.get("/health/db")
def database_health(
    db: Session = Depends(get_db),
):
    result = db.execute(text("SELECT 1"))

    return {
        "database": "ok",
        "result": result.scalar(),
    }