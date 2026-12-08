from getpass import getpass

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models.database_models import Order, User
from app.services.auth_service import hash_password


DEMO_ORDERS = (
    (12345, "demo.alex@example.com", "shipped", "Fan Courier", "2 business days", False),
    (54321, "demo.sam@example.com", "processing", "Sameday", "3 business days", True),
)


def seed_demo_orders() -> None:
    Base.metadata.create_all(bind=engine)

    with SessionLocal.begin() as db:
        demo_password_hash = None

        for order_id, email, status, carrier, delivery, can_cancel in DEMO_ORDERS:
            user = db.scalar(select(User).where(User.email == email))
            order = db.get(Order, order_id)

            if order is not None and (user is None or order.user_id != user.id):
                raise SystemExit(
                    f"Order #{order_id} belongs to another account. "
                    "Use a fresh demo database to avoid overwriting existing orders."
                )

            if user is None:
                if demo_password_hash is None:
                    password = getpass("Password for new demo accounts: ")

                    if len(password) < 8 or len(password.encode("utf-8")) > 72:
                        raise SystemExit(
                            "Use a password of at least 8 characters and at most 72 bytes."
                        )

                    demo_password_hash = hash_password(password)

                user = User(email=email, password_hash=demo_password_hash)
                db.add(user)
                db.flush()

            if order is None:
                db.add(
                    Order(
                        id=order_id,
                        user_id=user.id,
                        status=status,
                        carrier=carrier,
                        estimated_delivery=delivery,
                        can_cancel=can_cancel,
                    )
                )

    print("Demo orders are ready:")
    for order_id, email, *_ in DEMO_ORDERS:
        print(f"  {email} → #{order_id}")


if __name__ == "__main__":
    seed_demo_orders()