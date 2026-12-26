
from app.services.ingestion import (
    load_member_records,
    load_claim_records,
    normalize_phone,
)


def test_member_export_count():
    members = load_member_records()
    assert len(members) == 115


def test_member_ids_are_unique():
    members = load_member_records()
    ids = [member["member_id"] for member in members]

    assert len(ids) == len(set(ids))


def test_claim_export_count():
    claims = load_claim_records()
    assert len(claims) == 4


def test_phone_normalization():
    assert normalize_phone("(602) 555-0106") == "6025550106"
