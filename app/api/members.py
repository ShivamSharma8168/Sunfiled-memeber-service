
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models import GoldenMember, MemberAlias

router = APIRouter(prefix="/v1", tags=["Members"])


def member_response(member):
    return {
        "id": member.id,
        "member_id": member.canonical_member_id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "sex": member.sex,
        "birth_year": member.birth_year,
        "preferred_language": member.preferred_language,
        "phone": member.phone,
        "care_manager": member.care_manager,
        "risk_score": member.risk_score,
        "open_gaps": member.open_gaps or [],
        "last_contact_at": member.last_contact_at,
        "last_contact_outcome": member.last_contact_outcome,
        "outreach_consent": member.outreach_consent,
        "enrollment_status": member.enrollment_status,
        "needs_review": member.needs_review,
    }


@router.get("/members/{member_id}")
def get_member(
    member_id: str,
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    # First check whether the requested ID is an original source ID.
    alias = db.query(MemberAlias).filter_by(
        tenant_id=tenant_id,
        alias_member_id=member_id
    ).first()

    canonical_id = alias.golden_member_id if alias else member_id

    member = db.query(GoldenMember).filter_by(
        tenant_id=tenant_id,
        canonical_member_id=canonical_id
    ).first()

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    return member_response(member)


@router.get("/members")
def search_members(
    care_manager: str | None = None,
    enrollment_status: str | None = None,
    outreach_consent: str | None = None,
    needs_review: bool | None = None,
    q: str | None = Query(default=None, description="Search name or member ID"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    query = db.query(GoldenMember).filter(
        GoldenMember.tenant_id == tenant_id
    )

    if care_manager:
        query = query.filter(GoldenMember.care_manager == care_manager)

        if enrollment_status:
            query = query.filter(
                GoldenMember.enrollment_status == enrollment_status
            )

            if outreach_consent:
                query = query.filter(
                    GoldenMember.outreach_consent == outreach_consent
                )

                if needs_review is not None:
                    query = query.filter(GoldenMember.needs_review == needs_review)

                    if q:
                        search = f"%{q.strip()}%"
                        query = query.filter(
                            or_(
                                GoldenMember.first_name.ilike(search),
                                GoldenMember.last_name.ilike(search),
                                GoldenMember.canonical_member_id.ilike(search),
                            )
                        )

                        total = query.count()

                        members = (
                            query.order_by(GoldenMember.risk_score.desc())
                            .offset(offset)
                            .limit(limit)
                            .all()
                        )

                        return {
                            "total": total,
                            "limit": limit,
                            "offset": offset,
                            "members": [member_response(m) for m in members],
                        }


@router.get("/care-managers/{manager_id}/members")
def prioritized_members(
    manager_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    tenant_id: int = Header(default=1, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
):
    members = db.query(GoldenMember).filter(
        GoldenMember.tenant_id == tenant_id,
        GoldenMember.care_manager == manager_id,
        GoldenMember.enrollment_status == "active",
        GoldenMember.outreach_consent == "granted",
    ).all()

def priority_key(member):
    gaps = set(member.open_gaps or [])
    has_both_gaps = {"EED", "CBP"}.issubset(gaps)

    # Missing contact is treated as the oldest contact.
    contact_time = member.last_contact_at

    return (
        -float(member.risk_score or 0),
        0 if has_both_gaps else 1,
        contact_time is not None,
        contact_time,
        member.canonical_member_id,
    )

members.sort(key=priority_key)

return {
    "care_manager": manager_id,
    "total_actionable": len(members),
    "members": [member_response(m) for m in members[:limit]],
}
