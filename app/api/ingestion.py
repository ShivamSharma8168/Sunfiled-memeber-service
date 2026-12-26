
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IngestionJob

router = APIRouter(prefix="/v1", tags=["Ingestion"])


@router.post("/ingest", status_code=202)
def start_ingestion(
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    job_id = str(uuid4())

    job = IngestionJob(
        id=job_id,
        tenant_id=tenant_id,
        status="pending",
    )

    db.add(job)
    db.commit()

    return {
        "job_id": job_id,
        "status": "pending",
        "message": "Ingestion job queued successfully",
    }


@router.get("/ingest/{job_id}")
def get_ingestion_status(
    job_id: str,
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    job = db.query(IngestionJob).filter_by(
        id=job_id,
        tenant_id=tenant_id,
    ).first()

    if not job:
        raise HTTPException(status_code=404, detail="Ingestion job not found")

    return {
        "job_id": job.id,
        "status": job.status,
        "counts": job.counts or {},
        "error": job.error,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
    }
