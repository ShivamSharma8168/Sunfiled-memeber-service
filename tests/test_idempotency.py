
from app.services.claims import generate_claim_fingerprint


def test_same_claim_generates_same_fingerprint():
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


def test_changed_claim_generates_different_fingerprint():
    original = {
        "member_id": "SYN-M-500616",
        "code": "AWV",
        "service_date": "2026-11-16",
        "received_date": "2026-12-12",
    }

    changed = {
        **original,
        "code": "A1C-LAB",
    }

    assert (
        generate_claim_fingerprint(original)
        != generate_claim_fingerprint(changed)
    )
