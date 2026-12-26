
from itertools import combinations


# Names that can represent the same first name.
FIRST_NAME_ALIASES = {
    "walt": "walter",
    "walter": "walter",
    "bob": "robert",
    "robert": "robert",
    "bill": "william",
    "william": "william",
}


def normalize_name(value):
    return " ".join((value or "").strip().lower().split())


def canonical_first_name(value):
    name = normalize_name(value)
    return FIRST_NAME_ALIASES.get(name, name)


def compare_members(a, b):
    """
    Compare two normalized member records.

    Returns:
        decision: auto_merge, review, or separate
        confidence: deterministic comparison score
        reasons: matching fields
        """

    first_match = (
        canonical_first_name(a.get("first_name"))
        == canonical_first_name(b.get("first_name"))
    )

    last_match = (
        normalize_name(a.get("last_name"))
        == normalize_name(b.get("last_name"))
    )

    birth_match = a.get("birth_year") == b.get("birth_year")

    sex_match = (
        normalize_name(a.get("sex"))
        == normalize_name(b.get("sex"))
    )

    phone_a = a.get("phone")
    phone_b = b.get("phone")

    phone_match = bool(
        phone_a and phone_b and phone_a == phone_b
    )

    reasons = []

    if first_match:
        reasons.append("first_name_match_or_alias")

        if last_match:
            reasons.append("last_name_match")

            if birth_match:
                reasons.append("birth_year_match")

                if sex_match:
                    reasons.append("sex_match")

                    if phone_match:
                        reasons.append("phone_match")

                        score = (
                            0.25 * first_match
                            + 0.25 * last_match
                            + 0.20 * birth_match
                            + 0.10 * sex_match
                            + 0.20 * phone_match
                        )

                        # Strict automatic merge rule:
                        # Every identity signal must agree.
                        if all([
                            first_match,
                            last_match,
                            birth_match,
                            sex_match,
                            phone_match,
                        ]):
                            decision = "auto_merge"

                            # A combination of identity signals can justify
                            # manual review, but not an automatic merge.
                        elif (
                            last_match
                            and birth_match
                            and sex_match
                            and (first_match or phone_match)
                        ):
                            decision = "review"

                        else:
                            decision = "separate"

                            return {
                                "decision": decision,
                                "confidence": round(score, 2),
                                "reasons": reasons,
                            }


def find_duplicate_candidates(members):
    """
    Find candidate pairs.

    This O(n²) implementation is suitable for the small
    assessment dataset. Larger datasets should use blocking.
    """

    results = []

    for a, b in combinations(members, 2):
        # Don't compare a record with itself.
        if a["member_id"] == b["member_id"]:
            continue

        result = compare_members(a, b)

        if result["decision"] in ("auto_merge", "review"):
            results.append({
                "member_a": a["member_id"],
                "member_b": b["member_id"],
                **result,
            })

            return results
