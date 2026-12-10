from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.redis_client import (
    check_idempotency,
    store_idempotency,
)
from app.notification.models import (
    Notification,
    NotificationType,
    User,
)
from app.notification.schemas import (
    CreateNotificationRequest,
    CreateUserRequest,
)


class NotificationService:

    def create_user(
        self,
        db: Session,
        request: CreateUserRequest,
    ) -> User:

        user = User(
            name=request.name,
            email=request.email,
            phone=request.phone,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    def create_notification(
        self,
        db: Session,
        request: CreateNotificationRequest,
    ) -> tuple[Notification, bool]:

        # ---------------------------------------------------------
        # 1. Fast idempotency check using Redis.
        # ---------------------------------------------------------

        existing_id = check_idempotency(
            request.idempotency_key
        )

        if existing_id:
            existing = db.get(
                Notification,
                existing_id,
            )

            if existing:
                # True means this was an existing request.
                return existing, True

        # ---------------------------------------------------------
        # 2. PostgreSQL is the final idempotency safety net.
        #
        # Redis can expire, restart, or be temporarily unavailable.
        # The UNIQUE constraint in PostgreSQL is what ultimately
        # prevents duplicate records.
        # ---------------------------------------------------------

        existing = db.scalar(
            select(Notification).where(
                Notification.idempotency_key
                == request.idempotency_key
            )
        )

        if existing:
            store_idempotency(
                request.idempotency_key,
                existing.id,
            )

            return existing, True

        # ---------------------------------------------------------
        # 3. Validate user.
        # ---------------------------------------------------------

        user = db.get(
            User,
            request.user_id,
        )

        if user is None:
            raise ValueError("User not found.")

        # ---------------------------------------------------------
        # 4. Find notification type.
        # ---------------------------------------------------------

        notification_type = db.scalar(
            select(NotificationType).where(
                NotificationType.name
                == request.event
            )
        )

        if notification_type is None:
            raise ValueError(
                f"Notification type "
                f"'{request.event}' not found."
            )

        # ---------------------------------------------------------
        # 5. Create notification.
        # ---------------------------------------------------------

        notification = Notification(
            idempotency_key=request.idempotency_key,
            user_id=user.id,
            notification_type_id=notification_type.id,
            channel=request.channel,
            subject=request.subject,
            message=request.message,
        )

        db.add(notification)

        try:
            db.commit()

        except Exception:
            # Important:
            # If another request won the race and inserted
            # the same idempotency key, our transaction can fail.
            #
            # Roll back our failed transaction before doing
            # anything else with this DB session.
            db.rollback()

            existing = db.scalar(
                select(Notification).where(
                    Notification.idempotency_key
                    == request.idempotency_key
                )
            )

            if existing:
                store_idempotency(
                    request.idempotency_key,
                    existing.id,
                )

                return existing, True

            raise

        db.refresh(notification)

        # ---------------------------------------------------------
        # 6. Store ID in Redis.
        # ---------------------------------------------------------

        store_idempotency(
            request.idempotency_key,
            notification.id,
        )

        return notification, False

    def get_notification(
        self,
        db: Session,
        notification_id: str,
    ) -> Notification | None:

        return db.get(
            Notification,
            notification_id,
        )

    def list_user_notifications(
        self,
        db: Session,
        user_id: str,
    ) -> list[Notification]:

        statement = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
        )

        return list(
            db.scalars(statement).all()
        )


notification_service = NotificationService()
