
from app.database import Base, engine, SessionLocal
from app.models import Tenant


def initialize_database():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(
            Tenant.name == "Sunfield Accountable Care Network"
        ).first()

        if tenant is None:
            tenant = Tenant(
                name="Sunfield Accountable Care Network"
            )
            db.add(tenant)
            db.commit()

            print("Database initialized successfully.")
            print(f"Sunfield tenant ID: {tenant.id}")

    finally:
        db.close()


if __name__ == "__main__":
    initialize_database()
