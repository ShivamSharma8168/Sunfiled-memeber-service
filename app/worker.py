
import time
import logging
from datetime import datetime, timezone

from datetime import timedelta
from app.database import SessionLocal
from app.models import IngestionJob
from app.services.ingestion import (
    load_member_records,
    load_claim_records,
)
from app.services.merging import merge_all_members
from app.services.claims import ingest_claims

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sunfield.worker")



def recover_stale_jobs():
    db = SessionLocal()
    try:
        cutoff = now() - timedelta(minutes=10)

        stale_jobs = db.query(IngestionJob).filter(
            IngestionJob.status == "processing",
            IngestionJob.started_at < cutoff,
        ).all()

        for job in stale_jobs:
            job.status = "pending"
            job.started_at = None
            job.error = "Recovered after worker interruption"

            db.commit()

            if stale_jobs:
                logger.info("Recovered stale ingestion jobs: %s", len(stale_jobs))

    except Exception:
        db.rollback()
        logger.error("Stale job recovery failed")

    finally:
        db.close()

def now():
    return datetime.now(timezone.utc)


def claim_job():
    db = SessionLocal()

    try:
        job = (
            db.query(IngestionJob)
            .filter(IngestionJob.status == "pending")
            .order_by(IngestionJob.created_at.asc())
            .with_for_update(skip_locked=True)
            .first()
        )

        if not job:
            return None

        job.status = "processing"
        job.started_at = now()

        job_id = job.id
        tenant_id = job.tenant_id

        db.commit()
        return job_id, tenant_id

    except Exception:
        db.rollback()
        logger.exception("Could not claim ingestion job")
        return None

    finally:
        db.close()


def process_job(job_id, tenant_id):
    db = SessionLocal()

    try:
        logger.info("Processing ingestion job")

        # Load source data.
        members = load_member_records()
        claims = load_claim_records()

        # Merge members first so aliases exist for claims.
        merge_result = merge_all_members(
            db=db,
            tenant_id=tenant_id,
            members=members,
        )

        # Ingest claims after member merging.
        claim_result = ingest_claims(
            db=db,
            tenant_id=tenant_id,
            claims=claims,
        )

        counts = {
            "members_received": len(members),
            "claims_received": len(claims),
            "golden_members": merge_result.get("golden_members", 0),
            "members_created": merge_result.get("created", 0),
            "members_updated": merge_result.get("updated", 0),
            "duplicates_merged": merge_result.get("duplicates_merged", 0),
            "claims_created": claim_result.get("claims_created", 0),
            "claims_updated": claim_result.get("claims_updated", 0),
            "claims_unresolved": claim_result.get("claims_unresolved", 0),
        }

        job = db.query(IngestionJob).filter_by(id=job_id).first()
        job.status = "completed"
        job.counts = counts
        job.completed_at = now()

        db.commit()

        logger.info("Ingestion job completed successfully")

    except Exception as exc:
        db.rollback()

        job = db.query(IngestionJob).filter_by(id=job_id).first()

        if job:
            job.status = "failed"
            job.error = str(exc)[:2000]
            job.completed_at = now()
            db.commit()

            logger.exception("Ingestion job failed")

    finally:
        db.close()


def run_worker():
    logger.info("Sunfield ingestion worker started")

    while True:
        claimed = claim_job()

        if claimed:
            job_id, tenant_id = claimed
            process_job(job_id, tenant_id)
        else:
            time.sleep(2)


if __name__ == "__main__":
    run_worker()
