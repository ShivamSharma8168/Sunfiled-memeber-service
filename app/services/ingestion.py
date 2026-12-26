
import json
import re

from datetime import datetime, timezone
from pathlib import Path


DATA_DIR = Path("data")

MEMBER_FILES = [
    DATA_DIR / f"members_page_{page}.json"
    for page in range(1, 6)
]

CLAIMS_FILE = DATA_DIR / "recent_claims.json"


def read_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Missing input file: {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def extract_records(payload, record_type):
    """Extract records from either a JSON array or API response wrapper."""

    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        possible_keys = (
            ("members", "results", "data", "items")
            if record_type == "members"
            else ("claims", "results", "data", "items")
        )

        for key in possible_keys:
            if key in payload:
                value = payload[key]

                if isinstance(value, list):
                    return value

                if isinstance(value, dict):
                    try:
                        return extract_records(value, record_type)
                    except ValueError:
                        pass

                    raise ValueError(
                        f"Could not find {record_type} array in JSON response"
                    )


def parse_datetime(value):
    if not value:
        return None

    parsed = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed


def normalize_phone(value):
    if not value:
        return None

    digits = re.sub(r"\D", "", str(value))
    return digits or None


def normalize_member(record):
    required = [
        "member_id",
        "first_name",
        "last_name",
        "birth_year",
        "sex",
        "outreach_consent",
        "enrollment_status",
    ]

    for field in required:
        if record.get(field) is None:
            raise ValueError(
                f"Missing required member field: {field}"
            )

        return {
            "member_id": str(record["member_id"]).strip(),
            "first_name": " ".join(
                record["first_name"].split()
            ),
            "last_name": " ".join(
                record["last_name"].split()
            ),
            "sex": str(record["sex"]).strip().upper(),
            "birth_year": int(record["birth_year"]),
            "preferred_language": record.get("preferred_language"),
            "phone": normalize_phone(record.get("phone")),
            "care_manager": record.get("care_manager"),
            "risk_score": float(record.get("risk_score") or 0),
            "open_gaps": sorted(
                set(record.get("open_gaps") or [])
            ),
            "last_contact_at": parse_datetime(
                record.get("last_contact_at")
            ),
            "last_contact_outcome": record.get(
                "last_contact_outcome"
            ),
            "outreach_consent": str(
                record["outreach_consent"]
            ).strip().lower(),
            "enrollment_status": str(
                record["enrollment_status"]
            ).strip().lower(),
        }


def load_member_records():
    records = []

    for path in MEMBER_FILES:
        payload = read_json(path)
        page_records = extract_records(payload, "members")

        for record in page_records:
            records.append(normalize_member(record))

            member_ids = [record["member_id"] for record in records]

            if len(member_ids) != len(set(member_ids)):
                raise ValueError(
                    "Duplicate source member IDs found across export pages"
                )

            return records


def load_claim_records():
    payload = read_json(CLAIMS_FILE)
    return extract_records(payload, "claims")


def inspect_input_data():
    members = load_member_records()
    claims = load_claim_records()

    return {
        "member_count": len(members),
        "claim_count": len(claims),
        "member_ids_unique": True,
        "member_sample": members[:2],
        "claim_sample": claims[:2],
    }


if __name__ == "__main__":
    result = inspect_input_data()

    print("Input data loaded successfully")
    print(f"Members: {result['member_count']}")
    print(f"Claims: {result['claim_count']}")
    print(f"Unique member IDs: {result['member_ids_unique']}")
