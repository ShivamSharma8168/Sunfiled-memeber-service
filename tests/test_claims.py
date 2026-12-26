
from app.services.claims import (
    generate_claim_fingerprint,
    parse_claim_date,
)


def test_claim_fingerprint_is_deterministic():
    claim = {
        "member_id": "SYN-M-500616",
        "code": "AWV",
        "service_date": "2026-11-16",
        "received_date": "2026-12-12",
        "note": "informational",
    }

    first = generate_claim_fingerprint(claim)
    second = generate_claim_fingerprint(claim)

    assert first == second


def test_claim_fingerprint_changes_with_claim_data():
    first = {
        "member_id": "SYN-M-500616",
        "code": "AWV",
        "service_date": "2026-11-16",
        "received_date": "2026-12-12",
    }

    second = {
        **first,
        "code": "A1C-LAB",
    }

    assert generate_claim_fingerprint(first) != (
        generate_claim_fingerprint(second)
    )


def test_claim_date_is_timezone_aware():
    result = parse_claim_date("2026-11-16")

    assert result.tzinfo is not None
