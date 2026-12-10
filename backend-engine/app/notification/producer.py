from app.core.rabbitmq import (
    PROCESS_ROUTING_KEY,
    publish,
)


def publish_notification(
    notification_id: str,
):
    """
    Send only the notification ID through RabbitMQ.

    We intentionally don't send the complete notification object.

    PostgreSQL is the source of truth.

    RabbitMQ says:

        "Worker, process notification X."

    Worker then loads X from PostgreSQL.
    """

    message = {
        "notification_id": notification_id,
    }

    publish(
        message=message,
        routing_key=PROCESS_ROUTING_KEY,
    )
    