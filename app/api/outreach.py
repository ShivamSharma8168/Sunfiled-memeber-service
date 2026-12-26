
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GoldenMember, MemberAlias, OutreachOutcome
from app.schemas.outreach import OutreachRequest

router = APIRouter(prefix="/v1", tags=["Outreach"])


@router.post("/outreach", status_code=201)
def record_outreach(
    payload: OutreachRequest,
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    # Resolve original source ID to its golden member.
    alias = db.query(MemberAlias).filter_by(
        tenant_id=tenant_id,
        alias_member_id=payload.member_id
    ).first()

    canonical_id = alias.golden_member_id if alias else payload.member_id

    member = db.query(GoldenMember).filter_by(
        tenant_id=tenant_id,
        canonical_member_id=canonical_id
    ).first()

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Never permit outreach without explicit consent.
    if member.outreach_consent != "granted":
        raise HTTPException(
            status_code=403,
            detail="Outreach is not permitted: member consent is not granted"
        )

    if member.enrollment_status != "active":
        raise HTTPException(
            status_code=403,
            detail="Outreach is permitted only for active members"
        )

    contacted_at = payload.contacted_at or datetime.now(timezone.utc)

    if contacted_at.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="contacted_at must include a timezone"
        )

    outcome_record = OutreachOutcome(
        tenant_id=tenant_id,
        golden_member_id=member.id,
        outcome=payload.outcome,
        notes=payload.notes,
        contacted_at=contacted_at,
    )

    try:
        db.add(outcome_record)

        # Update the latest contact fields only if this is newer.
        if (
            member.last_contact_at is None
            or contacted_at > member.last_contact_at
        ):
            member.last_contact_at = contacted_at
            member.last_contact_outcome = payload.outcome

            db.commit()
            db.refresh(outcome_record)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Outreach outcome recorded",
        "outreach_id": outcome_record.id,
        "member_id": member.canonical_member_id,
        "outcome": outcome_record.outcome,
        "contacted_at": outcome_record.contacted_at,
    }
