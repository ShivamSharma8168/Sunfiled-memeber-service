
from app.services.matching import (
    compare_members,
    find_duplicate_candidates,
)


def make_member(
    member_id,
    first_name,
    last_name,
    birth_year=1953,
    sex="M",
    phone="6025550106",
):
    return {
        "member_id": member_id,
        "first_name": first_name,
        "last_name": last_name,
        "birth_year": birth_year,
        "sex": sex,
        "phone": phone,
    }


def test_walt_and_walter_match():
    a = make_member("M1", "Walt", "Villarreal")
    b = make_member("M2", "Walter", "Villarreal")

    result = compare_members(a, b)

    assert result["decision"] == "auto_merge"
    assert result["confidence"] == 1.0


def test_bob_and_robert_match():
    a = make_member("M1", "Bob", "Ashby", 1947,
    phone="6025550154")
    b = make_member("M2", "Robert", "Ashby", 1947,
    phone="6025550154")

    assert compare_members(a, b)["decision"] == "auto_merge"


def test_bill_and_william_match():
    a = make_member("M1", "Bill", "Figueroa", 1952,
    phone="6025550167")
    b = make_member("M2", "William", "Figueroa", 1952,
    phone="6025550167")

    assert compare_members(a, b)["decision"] == "auto_merge"


def test_phone_alone_never_merges():
    a = make_member("M1", "John", "Smith")
    b = make_member("M2", "David", "Jones")

    result = compare_members(a, b)

    assert result["decision"] == "separate"


def test_different_birth_year_requires_review():
    a = make_member("M1", "Walt", "Villarreal", 1953)
    b = make_member("M2", "Walter", "Villarreal", 1954)

    result = compare_members(a, b)

    assert result["decision"] == "review"


def test_different_phone_requires_review():
    a = make_member("M1", "Walt", "Villarreal")
    b = make_member(
        "M2", "Walter", "Villarreal",
        phone="6025550199",
    )

    result = compare_members(a, b)

    assert result["decision"] == "review"
