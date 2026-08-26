import asyncio
import logging
from app.infrastructure.database.session import async_session_maker
from app.analytics.domain.events import DomainEvent
from app.core.redis_client import get_redis_client
from sqlalchemy import select

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STREAM_KEY = "kairos:analytics:stream"
CONSUMER_GROUP = "kairos-projection-workers"


async def run_recovery():
    """
    Script de recuperación y despacho (ADR-B04 + Redis Streams).
    Lee eventos de PostgreSQL con estado PENDING, PROCESSING o FAILED (intentos < 3)
    y los publica en el Redis Stream si aún no fueron enviados recientemente.

    Usa una clave TTL en Redis para evitar re-encolar el mismo evento si el worker
    aún no lo procesó (debounce de 60s).
    """
    logger.info("Iniciando Redis Recovery / Dispatcher Script (Redis Streams)...")
    redis = await get_redis_client()

    # Crear el Consumer Group si no existe
    try:
        await redis.xgroup_create(STREAM_KEY, CONSUMER_GROUP, id="0", mkstream=True)
        logger.info(f"Consumer Group '{CONSUMER_GROUP}' inicializado.")
    except Exception as e:
        if "BUSYGROUP" not in str(e):
            logger.warning(f"xgroup_create: {e}")

    while True:
        try:
            async with async_session_maker() as session:
                result = await session.execute(
                    select(DomainEvent)
                    .where(DomainEvent.processing_status.in_(["PENDING", "PROCESSING", "FAILED"]))
                    .where(DomainEvent.processing_attempts < 3)
                    .order_by(DomainEvent.recorded_at.asc())
                    .limit(500)
                )
                events = result.scalars().all()

                enqueued = 0
                for event in events:
                    pushed_key = f"dispatched:{event.event_id}"
                    if not await redis.get(pushed_key):
                        # Publicar al Stream con XADD
                        await redis.xadd(
                            STREAM_KEY,
                            {"event_id": event.event_id, "event_type": event.event_type}
                        )
                        # Marcar que fue enviado por 60s (evitar saturar la cola)
                        await redis.setex(pushed_key, 60, "1")
                        enqueued += 1

                if enqueued > 0:
                    logger.info(f"Publicados {enqueued} eventos al Stream '{STREAM_KEY}'.")

        except Exception as e:
            logger.error(f"Error en recovery loop: {e}")

        await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(run_recovery())
    except KeyboardInterrupt:
        logger.info("Detenido por el usuario.")
