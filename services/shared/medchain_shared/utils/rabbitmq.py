import aio_pika
from typing import List

async def setup_rabbitmq_queue(
    channel: aio_pika.abc.AbstractChannel, 
    queue_name: str, 
    routing_keys: List[str]
) -> aio_pika.abc.AbstractQueue:
    """
    Configure de manière robuste une file d'attente avec sa Dead Letter Queue (DLQ).
    """
    # 1. Déclaration de l'Exchange principal (Topic)
    main_exchange = await channel.declare_exchange(
        "medchain.topic.exchange", 
        aio_pika.ExchangeType.TOPIC, 
        durable=True
    )
    
    # 2. Déclaration du Dead Letter Exchange (DLX)
    dlx_exchange = await channel.declare_exchange(
        "medchain.dlx.exchange", 
        aio_pika.ExchangeType.DIRECT, 
        durable=True
    )

    # 3. Création de la DLQ et liaison avec le DLX
    dlq_name = f"{queue_name}.dlq"
    dlq = await channel.declare_queue(dlq_name, durable=True)
    await dlq.bind(dlx_exchange, routing_key=dlq_name)

    # 4. Création de la file principale configurée pour transférer les échecs vers la DLX
    queue = await channel.declare_queue(
        queue_name, 
        durable=True,
        arguments={
            "x-dead-letter-exchange": "medchain.dlx.exchange",
            "x-dead-letter-routing-key": dlq_name
        }
    )

    # 5. Abonnement de la file principale aux événements (Routing Keys)
    for rk in routing_keys:
        await queue.bind(main_exchange, routing_key=rk)

    return queue