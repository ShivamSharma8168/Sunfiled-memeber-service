from app.api.members import router as members_router
from app.api.outreach import router as outreach_router
from app.api.ingestion import router as ingestion_router
from app.api.admin import router as admin_router



# from fastapi import FastAPI

# app = FastAPI(
#     title="Sunfield Member Service",
#     description="Tenant-aware member ingestion and care management API",
#     version="1.0.0",
# )


# @app.get("/")
# def root():
#     return {
#         "service": "Sunfield Member Service",
#         "status": "running",
#     }


# @app.get("/healthz")
# def health():
#     return {"status": "healthy"}


# @app.get("/readyz")
# def readiness():
#     return {"status": "ready"}



from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

app = FastAPI(
    title="Sunfield Member Service",
    description="Tenant-aware member ingestion and care management API",
    version="1.0.0",
)
app.include_router(members_router)

app.include_router(outreach_router)

app.include_router(ingestion_router)

app.include_router(admin_router)

@app.get("/")
def root():
    return {
        "service": "Sunfield Member Service",
        "status": "running",
    }


@app.get("/healthz")
def health():
    return {"status": "healthy"}


@app.get("/readyz")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )
