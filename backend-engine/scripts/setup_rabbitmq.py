from app.core.rabbitmq import setup_rabbitmq


if __name__ == "__main__":
    setup_rabbitmq()

    print(
        "RabbitMQ topology created."
    )