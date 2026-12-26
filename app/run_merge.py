
# from app.database import SessionLocal
# from app.services.ingestion import load_member_records
# from app.services.merging import merge_all_members


# def main():
#     db = SessionLocal()

#     try:
#         members = load_member_records()

#         tenant_id = 1

#         result = merge_all_members(
#             db=db,
#             tenant_id=tenant_id,
#             members=members,
#         )

#         print("\nMerge completed successfully")
#         print("----------------------------")

#         for key, value in result.items():
#             print(f"{key}: {value}")

#     finally:
#         db.close()


# if __name__ == "__main__":
#     main()



from app.database import SessionLocal
from app.services.ingestion import (
    load_member_records,
    load_claim_records,
)
from app.services.merging import merge_all_members
from app.services.claims import ingest_claims


def main():
    db = SessionLocal()

    try:
        tenant_id = 1

        members = load_member_records()
        claims = load_claim_records()

        member_result = merge_all_members(
            db=db,
            tenant_id=tenant_id,
            members=members,
        )

        claim_result = ingest_claims(
            db=db,
            tenant_id=tenant_id,
            claims=claims,
        )

        print("\nMember ingestion:")
        for key, value in member_result.items():
            print(f"{key}: {value}")

            print("\nClaims ingestion:")
            for key, value in claim_result.items():
                print(f"{key}: {value}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
