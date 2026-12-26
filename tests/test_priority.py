
from types import SimpleNamespace


def priority_key(member):
    gaps = set(member.open_gaps or [])
    has_both = {"EED", "CBP"}.issubset(gaps)

    return (
        -float(member.risk_score or 0),
        0 if has_both else 1,
        member.last_contact_at is not None,
        member.last_contact_at,
        member.canonical_member_id,
    )


def test_higher_risk_gets_priority():
    low = SimpleNamespace(
        risk_score=0.5,
        open_gaps=["EED"],
        last_contact_at=None,
        canonical_member_id="A",
    )
    high = SimpleNamespace(
        risk_score=2.0,
        open_gaps=["CBP"],
        last_contact_at=None,
        canonical_member_id="B",
    )

    assert sorted([low, high], key=priority_key)[0] == high


def test_both_gaps_win_risk_tie():
    single = SimpleNamespace(
        risk_score=1.0,
        open_gaps=["EED"],
        last_contact_at=None,
        canonical_member_id="A",
    )
    both = SimpleNamespace(
        risk_score=1.0,
        open_gaps=["EED", "CBP"],
        last_contact_at=None,
        canonical_member_id="B",
    )

    assert sorted([single, both], key=priority_key)[0] == both


def test_missing_contact_gets_priority():
    recent = SimpleNamespace(
        risk_score=1.0,
        open_gaps=["EED"],
        last_contact_at=__import__("datetime").datetime(2026, 12, 1),
        canonical_member_id="A",
    )
    missing = SimpleNamespace(
        risk_score=1.0,
        open_gaps=["EED"],
        last_contact_at=None,
        canonical_member_id="B",
    )

    assert sorted([recent, missing], key=priority_key)[0] == missing
