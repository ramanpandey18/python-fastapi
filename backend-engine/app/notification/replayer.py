import json

from app.core.rabbitmq import (
    DLQ_QUEUE,
    PROCESS_ROUTING_KEY,
    get_connection,
    publish,
)


def replay():
    """
    Replay messages from the Dead Letter Queue.

    DLQ exists because we don't want permanently failing
    notifications to block the normal queue.

    Replayer gives an operator a way to intentionally
    try those notifications again.
    """

    connection = get_connection()
    channel = connection.channel()

    print("Starting DLQ replayer...")

    while True:

        method, properties, body = (
            channel.basic_get(
                queue=DLQ_QUEUE,
                auto_ack=False,
            )
        )

        if method is None:
            print(
                "DLQ is empty. Replayer finished."
            )
            break

        message = json.loads(
            body.decode()
        )

        notification_id = message[
            "notification_id"
        ]

        print(
            f"Replaying notification "
            f"{notification_id}"
        )

        publish(
            message=message,
            routing_key=PROCESS_ROUTING_KEY,
        )

        # Remove it from DLQ only after successfully
        # publishing the replay message.
        channel.basic_ack(
            delivery_tag=method.delivery_tag
        )

    connection.close()


if __name__ == "__main__":
    replay()