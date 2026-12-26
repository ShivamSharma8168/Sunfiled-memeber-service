
from collections import defaultdict
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import (
    GoldenMember,
    SourceRecord,
    MemberAlias,
    MergeAudit,
)

from app.services.matching import (
    find_duplicate_candidates,
)


CONSENT_PRIORITY = {
    "granted": 1,
    "unknown": 2,
    "revoked": 3,
}


def merge_groups(members):
    """
    Group records connected by high-confidence automatic matches.
    Review candidates are deliberately not merged.
    """

    parent = list(range(len(members)))

def find(x):
    if parent[x] != x:
        parent[x] = find(parent[x])
        return parent[x]

def union(a, b):
    root_a = find(a)
    root_b = find(b)

    if root_a != root_b:
        parent[root_b] = root_a

        index = {
            member["member_id"]: i
            for i, member in enumerate(members)
        }

        candidates = find_duplicate_candidates(members)

        for candidate in candidates:
            if candidate["decision"] == "auto_merge":
                union(
                    index[candidate["member_a"]],
                    index[candidate["member_b"]],
                )

                groups = defaultdict(list)

                for i, member in enumerate(members):
                    groups[find(i)].append(member)

                    return list(groups.values())


def resolve_values(group):
    """Apply deterministic survivorship rules to a group."""

    ordered = sorted(
        group,
        key=lambda m: m["member_id"],
    )

    conflicts = {}
    needs_review = False

def distinct_values(field):
    return {
        str(m[field])
        for m in ordered
        if m.get(field) is not None
    }

# Consent: most restrictive wins.
consent = max(
    (m["outreach_consent"] for m in ordered),
    key=lambda value: CONSENT_PRIORITY[value],
)

# Risk: highest score wins.
risk_score = max(
    m.get("risk_score") or 0
    for m in ordered
)

# Gaps: union of all source gaps.
open_gaps = sorted({
    gap
    for m in ordered
    for gap in (m.get("open_gaps") or [])
})

# Last contact: latest timezone-aware timestamp.
contacts = [
    m["last_contact_at"]
    for m in ordered
    if m.get("last_contact_at") is not None
]

latest_contact = max(contacts) if contacts else None

latest_outcomes = [
    m.get("last_contact_outcome")
    for m in ordered
    if m.get("last_contact_at") == latest_contact
    and latest_contact is not None
]

last_outcome = (
    sorted(set(latest_outcomes))[0]
    if latest_outcomes
    else None
)

# Enrollment: deceased takes precedence.
statuses = distinct_values("enrollment_status")

if "deceased" in statuses:
    enrollment = "deceased"
elif len(statuses) == 1:
    enrollment = next(iter(statuses))
else:
    enrollment = "active" if "active" in statuses else "pending"
    conflicts["enrollment_status"] = sorted(statuses)
    needs_review = True

    # Care manager: do not arbitrarily choose when conflicting.
    managers = distinct_values("care_manager")

    if len(managers) > 1:
        care_manager = None
        conflicts["care_manager"] = sorted(managers)
        needs_review = True
    else:
        care_manager = next(iter(managers), None)

        # Demographic conflicts are preserved and flagged.
        for field in (
            "first_name",
            "last_name",
            "sex",
            "birth_year",
            "preferred_language",
            "phone",
        ):
            values = distinct_values(field)

            if len(values) > 1:
                conflicts[field] = sorted(values)
                needs_review = True

                # Deterministic representative values.
                # Original values remain available in source_records.
                result = dict(ordered[0])

                for field in (
                    "first_name",
                    "last_name",
                    "sex",
                    "birth_year",
                    "preferred_language",
                    "phone",
                ):
                    result[field] = next(
                        (
                            m[field]
                            for m in ordered
                            if m.get(field) is not None
                        ),
                        None,
                    )

                    result.update({
                        "member_id": ordered[0]["member_id"],
                        "care_manager": care_manager,
                        "risk_score": risk_score,
                        "open_gaps": open_gaps,
                        "last_contact_at": latest_contact,
                        "last_contact_outcome": last_outcome,
                        "outreach_consent": consent,
                        "enrollment_status": enrollment,
                    })

                    if len(group) > 1:
                        needs_review = needs_review or bool(conflicts)

                        return result, conflicts, needs_review


def upsert_golden_member(db, tenant_id, canonical_id,
values, needs_review):

    member = db.query(GoldenMember).filter_by(
        tenant_id=tenant_id,
        canonical_member_id=canonical_id,
    ).first()

    fields = [
        "first_name",
        "last_name",
        "sex",
        "birth_year",
        "preferred_language",
        "phone",
        "care_manager",
        "risk_score",
        "open_gaps",
        "last_contact_at",
        "last_contact_outcome",
        "outreach_consent",
        "enrollment_status",
    ]

    if member is None:
        member = GoldenMember(
            tenant_id=tenant_id,
            canonical_member_id=canonical_id,
            **{field: values[field] for field in fields},
            needs_review=needs_review,
        )
        db.add(member)
        db.flush()
    else:
        for field in fields:
            setattr(member, field, values[field])

            member.needs_review = needs_review

            return member

def make_json_safe(value):
    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [make_json_safe(item) for item in value]

    return value

def persist_group(db, tenant_id, group):
    values, conflicts, needs_review = resolve_values(group)

    canonical_id = values["member_id"]

    golden = upsert_golden_member(
        db,
        tenant_id,
        canonical_id,
        values,
        needs_review,
    )

    db.flush()

    for source in group:
        source_id = source["member_id"]

        # Preserve the complete original imported record.
        source_record = db.query(SourceRecord).filter_by(
            tenant_id=tenant_id,
            source_member_id=source_id,
        ).first()

        if source_record is None:
            source_record = SourceRecord(
                tenant_id=tenant_id,
                source_member_id=source_id,
                raw_data=make_json_safe(source),
                golden_member_id=golden.id,
            )
            db.add(source_record)
        else:
            source_record.raw_data = make_json_safe(source)
            source_record.golden_member_id = golden.id

            # Every original ID resolves to the golden record.
            alias = db.query(MemberAlias).filter_by(
                tenant_id=tenant_id,
                alias_member_id=source_id,
            ).first()

            if alias is None:
                db.add(MemberAlias(
                    tenant_id=tenant_id,
                    alias_member_id=source_id,
                    golden_member_id=golden.id,
                ))
            else:
                alias.golden_member_id = golden.id

                # Record each non-canonical identity merge.
                if source_id != canonical_id:
                    audit = db.query(MergeAudit).filter_by(
                        tenant_id=tenant_id,
                        surviving_member_id=golden.id,
                        merged_member_reference=source_id,
                    ).first()

                    if audit is None:
                        db.add(MergeAudit(
                            tenant_id=tenant_id,
                            surviving_member_id=golden.id,
                            merged_member_reference=source_id,
                            match_confidence=1.0,
                            decision_reason=(
                                "All five identity signals matched "
                                "under the approved matching rules."
                            ),
                            field_conflicts=conflicts,
                        ))
                    else:
                        audit.field_conflicts = conflicts

                        return golden


def merge_all_members(db: Session, tenant_id: int, members):
    """
    Persist all golden records in one database transaction.
    """

    groups = merge_groups(members)

    created = 0
    updated = 0
    merged = 0

    try:
        for group in groups:
            canonical_id = min(
                member["member_id"]
                for member in group
            )

            existing = db.query(GoldenMember).filter_by(
                tenant_id=tenant_id,
                canonical_member_id=canonical_id,
            ).first()

            if existing:
                updated += 1
            else:
                created += 1

                persist_group(db, tenant_id, group)

                if len(group) > 1:
                    merged += len(group) - 1

                    db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "golden_members": len(groups),
        "created": created,
        "updated": updated,
        "duplicates_merged": merged,
        "source_records": len(members),
    }
