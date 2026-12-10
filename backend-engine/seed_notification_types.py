from sqlalchemy import select

from app.core.database import SessionLocal
from app.notification.models import NotificationType


notification_types = [
    ("ORDER_PLACED", "Order was successfully placed."),
    ("PAYMENT_SUCCESS", "Payment was successfully completed."),
    ("PAYMENT_FAILED", "Payment failed."),
    ("PASSWORD_RESET", "Password reset requested."),
    ("LOGIN_ALERT", "New login detected."),
]


def seed():
    db = SessionLocal()

    try:
        for name, description in notification_types:

            existing = db.scalar(
                select(NotificationType).where(
                    NotificationType.name == name
                )
            )

            if existing is not None:
                continue

            notification_type = NotificationType(
                name=name,
                description=description,
            )

            db.add(notification_type)

        db.commit()

        print("Notification types seeded.")

    finally:
        db.close()


if __name__ == "__main__":
    seed()