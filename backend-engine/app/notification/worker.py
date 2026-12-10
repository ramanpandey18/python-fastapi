import json
import time
from datetime import datetime, timedelta

import pika
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.rabbitmq import (
    DLQ_ROUTING_KEY,
    PROCESS_QUEUE,
    RETRY_ROUTING_KEY,
    get_connection,
    publish,
)
from app.notification.models import (
    DeliveryAttempt,
    Notification,
    NotificationStatus,
)


MAX_RETRY_DELAY_SECONDS = 30


def fake_provider(notification: Notification):
    """
    Fake email/SMS/push provider.

    We don't want to integrate real providers while learning
    the backend architecture.

    For testing failures, make the message contain:

        FAIL

    Example:

        "FAIL provider timeout"

    This allows us to test:

        success
        failure
        retry
        DLQ
        replayer
    """

    if "FAIL" in notification.message.upper():
        raise RuntimeError(
            "Fake provider failure."
        )

    # Simulate a tiny amount of work.
    time.sleep(0.5)


def calculate_retry_delay(
    retry_count: int,
) -> int:
    """
    Exponential backoff:

        retry 1 -> 2 seconds
        retry 2 -> 4 seconds
        retry 3 -> 8 seconds

    Capped so our demo system doesn't wait forever.
    """

    delay = 2 ** retry_count

    return min(
        delay,
        MAX_RETRY_DELAY_SECONDS,
    )


def process_notification(
    notification_id: str,
):
    """
    Process one notification.

    PostgreSQL is the source of truth.
    """

    db: Session = SessionLocal()

    try:
        notification = db.get(
            Notification,
            notification_id,
        )

        if notification is None:
            return

        # ---------------------------------------------------------
        # Idempotent worker behavior.
        #
        # RabbitMQ can deliver a message more than once.
        #
        # If the notification is already SENT, don't send it again.
        # ---------------------------------------------------------

        if notification.status == NotificationStatus.SENT:
            return

        notification.status = (
            NotificationStatus.PROCESSING
        )

        db.commit()

        attempt_number = (
            notification.retry_count + 1
        )

        attempt = DeliveryAttempt(
            notification_id=notification.id,
            attempt_number=attempt_number,
            status=NotificationStatus.PROCESSING,
            started_at=datetime.utcnow(),
        )

        db.add(attempt)
        db.commit()
        db.refresh(attempt)

        try:
            # -----------------------------------------------------
            # Actual provider call.
            # -----------------------------------------------------

            fake_provider(notification)

            # -----------------------------------------------------
            # Success.
            # -----------------------------------------------------

            notification.status = (
                NotificationStatus.SENT
            )

            notification.sent_at = (
                datetime.utcnow()
            )

            attempt.status = (
                NotificationStatus.SENT
            )

            attempt.completed_at = (
                datetime.utcnow()
            )

            db.commit()

        except Exception as exc:

            attempt.status = (
                NotificationStatus.FAILED
            )

            attempt.error_message = str(exc)

            attempt.completed_at = (
                datetime.utcnow()
            )

            notification.retry_count += 1

            if (
                notification.retry_count
                < notification.max_retries
            ):
                # ---------------------------------------------
                # Retry available.
                # ---------------------------------------------

                delay = calculate_retry_delay(
                    notification.retry_count
                )

                notification.status = (
                    NotificationStatus.FAILED
                )

                notification.next_retry_at = (
                    datetime.utcnow()
                    + timedelta(seconds=delay)
                )

                db.commit()

                publish(
                    message={
                        "notification_id":
                            notification.id
                    },
                    routing_key=RETRY_ROUTING_KEY,
                    expiration_ms=delay * 1000,
                )

            else:
                # ---------------------------------------------
                # Retry limit reached.
                #
                # Move message to DLQ.
                # ---------------------------------------------

                notification.status = (
                    NotificationStatus.FAILED
                )

                notification.next_retry_at = None

                db.commit()

                publish(
                    message={
                        "notification_id":
                            notification.id
                    },
                    routing_key=DLQ_ROUTING_KEY,
                )

    finally:
        db.close()


def callback(
    channel,
    method,
    properties,
    body,
):
    """
    RabbitMQ consumer callback.
    """

    try:
        message = json.loads(
            body.decode()
        )

        notification_id = message[
            "notification_id"
        ]

        process_notification(
            notification_id
        )

        # Acknowledge only after processing.
        channel.basic_ack(
            delivery_tag=method.delivery_tag
        )

    except Exception:
        # Don't acknowledge a message if our processing
        # itself failed unexpectedly.
        #
        # Requeue lets RabbitMQ try again.
        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=True,
        )


def start_worker():
    """
    Start the notification worker.
    """

    connection = get_connection()
    channel = connection.channel()

    channel.basic_qos(
        prefetch_count=1
    )

    channel.basic_consume(
        queue=PROCESS_QUEUE,
        on_message_callback=callback,
    )

    print(
        "Notification worker started..."
    )

    channel.start_consuming()


if __name__ == "__main__":
    start_worker()