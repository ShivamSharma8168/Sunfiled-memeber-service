
import hashlib
import json

from datetime import datetime, timezone

from app.models import Claim, MemberAlias


def parse_claim_date(value):
    if not value:
        raise ValueError("Claim date is missing")

    parsed = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed


def generate_claim_fingerprint(claim):
    """
    Generate a deterministic fingerprint because the
    supplied export does not provide a claim ID.
    """

    canonical = json.dumps(
        claim,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def ingest_claims(db, tenant_id, claims):
    created = 0
    updated = 0
    unresolved = 0

    for raw in claims:
        member_id = str(
            raw.get("member_id") or raw.get("source_member_id") or ""
        ).strip()

        if not member_id:
            raise ValueError("Claim is missing member_id")

        fingerprint = generate_claim_fingerprint(raw)

        alias = db.query(MemberAlias).filter_by(
            tenant_id=tenant_id,
            alias_member_id=member_id,
        ).first()

        golden_member_id = (
            alias.golden_member_id if alias else None
        )

        if golden_member_id is None:
            unresolved += 1

            service_date = parse_claim_date(raw["service_date"])
            received_date = parse_claim_date(raw["received_date"])

            claim = db.query(Claim).filter_by(
                tenant_id=tenant_id,
                claim_fingerprint=fingerprint,
            ).first()

            if claim is None:
                claim = Claim(
                    tenant_id=tenant_id,
                    golden_member_id=golden_member_id,
                    source_member_id=member_id,
                    claim_fingerprint=fingerprint,
                    code=raw["code"],
                    service_date=service_date,
                    received_date=received_date,
                    note=raw.get("note"),
                )
                db.add(claim)
                created += 1
            else:
                # Reconcile the existing claim without duplicating it.
                claim.golden_member_id = golden_member_id
                claim.source_member_id = member_id
                claim.code = raw["code"]
                claim.service_date = service_date
                claim.received_date = received_date
                claim.note = raw.get("note")
                updated += 1

                db.commit()

                return {
                    "claims_received": len(claims),
                    "claims_created": created,
                    "claims_updated": updated,
                    "claims_unresolved": unresolved,
                }
