
from app.database import SessionLocal
from app.services.ingestion import load_member_records
from app.services.merging import merge_all_members


def main():
    db = SessionLocal()

    try:
        members = load_member_records()

        tenant_id = 1

        result = merge_all_members(
            db=db,
            tenant_id=tenant_id,
            members=members,
        )

        print("\nMerge completed successfully")
        print("----------------------------")

        for key, value in result.items():
            print(f"{key}: {value}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
