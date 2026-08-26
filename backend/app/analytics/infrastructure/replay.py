import logging
from sqlalchemy import text, update
from app.infrastructure.database.session import async_session_maker
from app.analytics.domain.events import DomainEvent

logger = logging.getLogger(__name__)

class AnalyticsReplay:
    """
    Gestiona el truncado y reconstrucción completa de las proyecciones (Replay)
    para auditar y verificar el sistema.
    """
    
    @staticmethod
    async def run_replay():
        logger.info("Iniciando Analytics Replay...")
        
        async with async_session_maker() as session:
            # 1. Truncate projections and checkpoints
            logger.info("Borrando AnalyticsDailyMetric...")
            await session.execute(text("TRUNCATE TABLE analytics_daily_metrics RESTART IDENTITY CASCADE"))
            
            logger.info("Borrando AnalyticsWorkflowMetric...")
            await session.execute(text("TRUNCATE TABLE analytics_workflow_metrics RESTART IDENTITY CASCADE"))
            
            logger.info("Borrando ProjectionCheckpoints...")
            await session.execute(text("TRUNCATE TABLE projection_checkpoints RESTART IDENTITY CASCADE"))
            
            # 2. Reset DomainEvents processing_status to PENDING
            logger.info("Reseteando DomainEvents a PENDING...")
            await session.execute(
                update(DomainEvent).values(
                    processing_status="PENDING",
                    processing_attempts=0,
                    last_error=None
                )
            )
            
            await session.commit()
            logger.info("Replay preparado exitosamente. El ProjectionWorker reconstruirá las métricas.")
