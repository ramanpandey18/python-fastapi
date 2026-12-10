import json

import pika

from app.core.config import settings


RABBITMQ_URL = settings.rabbitmq_url

EXCHANGE_NAME = "notifications"

PROCESS_ROUTING_KEY = "process"
RETRY_ROUTING_KEY = "retry"
DLQ_ROUTING_KEY = "dlq"

PROCESS_QUEUE = "notification_queue"
RETRY_QUEUE = "notification_retry_queue"
DLQ_QUEUE = "notification_dlq"


def get_connection():
    parameters = pika.URLParameters(
        RABBITMQ_URL
    )

    return pika.BlockingConnection(
        parameters
    )


def setup_rabbitmq():

    connection = get_connection()
    channel = connection.channel()

    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="direct",
        durable=True,
    )

    channel.queue_declare(
        queue=PROCESS_QUEUE,
        durable=True,
    )

    channel.queue_bind(
        queue=PROCESS_QUEUE,
        exchange=EXCHANGE_NAME,
        routing_key=PROCESS_ROUTING_KEY,
    )

    channel.queue_declare(
        queue=RETRY_QUEUE,
        durable=True,
        arguments={
            "x-dead-letter-exchange": EXCHANGE_NAME,
            "x-dead-letter-routing-key":
                PROCESS_ROUTING_KEY,
        },
    )

    channel.queue_bind(
        queue=RETRY_QUEUE,
        exchange=EXCHANGE_NAME,
        routing_key=RETRY_ROUTING_KEY,
    )

    channel.queue_declare(
        queue=DLQ_QUEUE,
        durable=True,
    )

    channel.queue_bind(
        queue=DLQ_QUEUE,
        exchange=EXCHANGE_NAME,
        routing_key=DLQ_ROUTING_KEY,
    )

    connection.close()


def publish(
    message: dict,
    routing_key: str,
    expiration_ms: int | None = None,
):

    connection = get_connection()
    channel = connection.channel()

    properties = pika.BasicProperties(
        delivery_mode=2,
        content_type="application/json",
        expiration=(
            str(expiration_ms)
            if expiration_ms is not None
            else None
        ),
    )

    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key=routing_key,
        body=json.dumps(message),
        properties=properties,
    )

    connection.close()