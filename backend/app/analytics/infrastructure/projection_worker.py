import asyncio
import hashlib
import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import async_session_maker
from app.analytics.domain.events import DomainEvent
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric
from app.analytics.projections.checkpoints import ProjectionCheckpoint
from app.analytics.projections.sla_metrics import AnalyticsSlaMetric
from app.analytics.projections.workload_metrics import AnalyticsWorkloadMetric
from app.analytics.projections.process_mining import AnalyticsProcessMining
from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric, OperationalCostRate
from app.analytics.projections.customer_metrics import AnalyticsCustomerMetric

logger = logging.getLogger(__name__)

STREAM_KEY = "kairos:analytics:stream"
CONSUMER_GROUP = "kairos-projection-workers"
CONSUMER_NAME = "worker-1"  # Cada instancia debería tener un nombre único
BLOCK_MS = 5000             # Esperar hasta 5s por nuevos mensajes (long-poll)


class ProjectionWorker:
    """
    Worker en background que consume del Redis Stream (ADR-B05: At-least-once delivery)
    y actualiza las proyecciones de Analytics de forma idempotente (ADR-B03).

    Redis Streams + Consumer Groups garantizan:
    - Acknowledgements (XACK)
    - Pending entries y reintentos
    - Recuperación de workers muertos
    """

    def __init__(self, batch_size: int = 10, consumer_name: str = CONSUMER_NAME):
        self.batch_size = batch_size
        self.consumer_name = consumer_name
        self._running = False

    async def start(self):
        logger.info(f"Iniciando ProjectionWorker ({self.consumer_name}) con Redis Streams...")
        self._running = True

        redis = await self._get_redis()
        await self._ensure_consumer_group(redis)

        while self._running:
            try:
                await self._process_stream(redis)
            except Exception as e:
                logger.error(f"Error en Projection Worker loop: {e}")
                await asyncio.sleep(5)

    def stop(self):
        logger.info("Deteniendo ProjectionWorker...")
        self._running = False

    async def _get_redis(self):
        from app.core.redis_client import get_redis_client
        return await get_redis_client()

    async def _ensure_consumer_group(self, redis):
        """Crea el Consumer Group si no existe (idempotente)."""
        try:
            await redis.xgroup_create(STREAM_KEY, CONSUMER_GROUP, id="0", mkstream=True)
            logger.info(f"Consumer Group '{CONSUMER_GROUP}' creado.")
        except Exception as e:
            if "BUSYGROUP" in str(e):
                logger.debug(f"Consumer Group '{CONSUMER_GROUP}' ya existe.")
            else:
                raise

    async def _process_stream(self, redis):
        """
        Lee mensajes del stream con XREADGROUP (blocking).
        Cada mensaje es un event_id que apunta al DomainEvent en PostgreSQL.
        """
        # XREADGROUP: lee hasta batch_size mensajes nuevos (">"), bloqueando BLOCK_MS ms
        messages = await redis.xreadgroup(
            CONSUMER_GROUP,
            self.consumer_name,
            {STREAM_KEY: ">"},
            count=self.batch_size,
            block=BLOCK_MS
        )

        if not messages:
            return

        for stream_name, entries in messages:
            for entry_id, fields in entries:
                event_id = fields.get("event_id")
                if not event_id:
                    await redis.xack(STREAM_KEY, CONSUMER_GROUP, entry_id)
                    continue

                success = await self._process_event(event_id)

                if success:
                    # ACK: el evento fue procesado correctamente
                    await redis.xack(STREAM_KEY, CONSUMER_GROUP, entry_id)
                else:
                    # No ACK: quedará en Pending Entries para reintentos
                    logger.warning(f"Evento {event_id} no procesado, quedará pendiente para reintento.")

    async def _process_event(self, event_id: str) -> bool:
        """
        Carga el DomainEvent desde PostgreSQL y despacha a cada proyección.
        Retorna True si fue procesado (o ya estaba procesado), False si falla.
        """
        try:
            async with async_session_maker() as session:
                result = await session.execute(
                    select(DomainEvent).where(DomainEvent.event_id == event_id)
                )
                event = result.scalars().first()

                if not event:
                    logger.warning(f"Evento {event_id} no encontrado en BD. Puede haberse eliminado.")
                    return True  # ACK de todas formas para no bloquear la cola

                if event.processing_status == "PROCESSED":
                    return True  # Idempotente: ya procesado

                # Marcar como PROCESSING
                event.processing_status = "PROCESSING"
                event.processing_attempts += 1
                await session.commit()

            # Procesar cada proyección de forma independiente
            await self._process_daily_metrics(event)
            await self._process_workflow_metrics(event)
            await self._process_sla_metrics(event)
            await self._process_workload_metrics(event)
            await self._process_process_mining(event)
            await self._process_financial_metrics(event)
            await self._process_customer_metrics(event)

            # Marcar como PROCESSED
            async with async_session_maker() as session:
                result = await session.execute(
                    select(DomainEvent).where(DomainEvent.event_id == event_id)
                )
                evt = result.scalars().first()
                if evt:
                    evt.processing_status = "PROCESSED"
                    evt.processed_at = datetime.now(timezone.utc)
                    evt.last_error = None
                await session.commit()

            return True

        except Exception as e:
            logger.error(f"Error procesando evento {event_id}: {e}")
            async with async_session_maker() as session:
                result = await session.execute(
                    select(DomainEvent).where(DomainEvent.event_id == event_id)
                )
                evt = result.scalars().first()
                if evt:
                    evt.processing_status = "FAILED"
                    evt.last_error = str(e)
                await session.commit()
            return False

    # ─────────────────────────────────────────────────────────────────────────
    # Idempotency helper (ADR-B03)
    # ─────────────────────────────────────────────────────────────────────────

    async def _check_and_mark_processed(
        self, session: AsyncSession, projection_name: str, event_id: str
    ) -> bool:
        from sqlalchemy import exc
        checkpoint = ProjectionCheckpoint(projection_name=projection_name, event_id=event_id)
        session.add(checkpoint)
        try:
            await session.flush()
            return True
        except exc.IntegrityError:
            await session.rollback()
            return False

    # ─────────────────────────────────────────────────────────────────────────
    # Proyecciones B1/B2 (sin cambios de lógica interna)
    # ─────────────────────────────────────────────────────────────────────────

    async def _process_daily_metrics(self, event: DomainEvent):
        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "daily_metrics", event.event_id):
                return

            date_str = event.occurred_at.strftime("%Y-%m-%d")
            result = await session.execute(
                select(AnalyticsDailyMetric).where(AnalyticsDailyMetric.date_ref == date_str)
            )
            metric = result.scalars().first()
            if not metric:
                metric = AnalyticsDailyMetric(
                    date_ref=date_str, expedientes_created=0, expedientes_completed=0,
                    tasks_completed=0, workflows_started=0, workflows_completed=0,
                    sla_breaches=0, revenue=0
                )
                session.add(metric)

            if event.event_type == "ExpedienteCreated":
                metric.expedientes_created += 1
            elif event.event_type == "TaskCompleted":
                metric.tasks_completed += 1
            elif event.event_type == "ExpedienteCompleted":
                metric.expedientes_completed += 1

            await session.commit()

    async def _process_workflow_metrics(self, event: DomainEvent):
        valid = ["ExpedienteCreated", "ExpedienteCompleted", "SlaBreach",
                 "TaskStarted", "TaskCompleted", "WorkflowWaiting", "WorkflowStepCompleted"]
        if event.event_type not in valid:
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "workflow_metrics", event.event_id):
                return

            date_str = event.occurred_at.strftime("%Y-%m-%d")
            workflow_type = await self._resolve_workflow_type(event, session)

            result = await session.execute(
                select(AnalyticsWorkflowMetric)
                .where(AnalyticsWorkflowMetric.date_ref == date_str)
                .where(AnalyticsWorkflowMetric.workflow_type == workflow_type)
            )
            metric = result.scalars().first()
            if not metric:
                metric = AnalyticsWorkflowMetric(
                    workflow_type=workflow_type, date_ref=date_str,
                    started_count=0, completed_count=0, total_duration_seconds=0.0,
                    total_active_time_seconds=0.0, total_waiting_time_seconds=0.0,
                    total_queue_time_seconds=0.0, sla_met_count=0, sla_breach_count=0
                )
                session.add(metric)

            if event.event_type == "ExpedienteCreated":
                metric.started_count += 1
            elif event.event_type == "ExpedienteCompleted":
                metric.completed_count += 1
                metric.total_duration_seconds += event.payload.get("duration_seconds", 0)
                if event.payload.get("sla_met", True):
                    metric.sla_met_count += 1
            elif event.event_type == "SlaBreach":
                metric.sla_breach_count += 1
            elif event.event_type == "TaskCompleted":
                metric.total_active_time_seconds += event.payload.get("active_time_seconds", 0)

            await session.commit()

    async def _process_sla_metrics(self, event: DomainEvent):
        if event.event_type not in ["TaskCompleted", "ExpedienteCompleted", "SlaBreach"]:
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "sla_metrics", event.event_id):
                return

            date_str = event.occurred_at.strftime("%Y-%m-%d")
            workflow_type = await self._resolve_workflow_type(event, session)

            result = await session.execute(
                select(AnalyticsSlaMetric)
                .where(AnalyticsSlaMetric.date_ref == date_str)
                .where(AnalyticsSlaMetric.workflow_type == workflow_type)
            )
            metric = result.scalars().first()
            if not metric:
                metric = AnalyticsSlaMetric(
                    workflow_type=workflow_type, date_ref=date_str,
                    total_evaluated=0, on_time=0, at_risk=0, breached=0
                )
                session.add(metric)

            if event.event_type == "SlaBreach":
                metric.total_evaluated += 1
                metric.breached += 1
            elif event.event_type in ["TaskCompleted", "ExpedienteCompleted"]:
                metric.total_evaluated += 1
                if event.payload.get("sla_breached"):
                    metric.breached += 1
                elif event.payload.get("sla_at_risk"):
                    metric.at_risk += 1
                else:
                    metric.on_time += 1

            await session.commit()

    async def _process_workload_metrics(self, event: DomainEvent):
        if event.event_type not in ["TaskCreated", "TaskCompleted", "UserLogin"]:
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "workload_metrics", event.event_id):
                return

            date_str = event.occurred_at.strftime("%Y-%m-%d")
            result = await session.execute(
                select(AnalyticsWorkloadMetric).where(AnalyticsWorkloadMetric.date_ref == date_str)
            )
            metric = result.scalars().first()
            if not metric:
                metric = AnalyticsWorkloadMetric(
                    date_ref=date_str, active_users=0, tasks_pending_start=0,
                    tasks_created=0, tasks_completed=0, tasks_pending_end=0
                )
                session.add(metric)

            if event.event_type == "TaskCreated":
                metric.tasks_created += 1
                metric.tasks_pending_end += 1
            elif event.event_type == "TaskCompleted":
                metric.tasks_completed += 1
                if metric.tasks_pending_end > 0:
                    metric.tasks_pending_end -= 1
            elif event.event_type == "UserLogin":
                metric.active_users += 1

            await session.commit()

    # ─────────────────────────────────────────────────────────────────────────
    # Proyecciones B3
    # ─────────────────────────────────────────────────────────────────────────

    async def _process_process_mining(self, event: DomainEvent):
        """
        Actualiza la proyección de Process Mining.
        Solo procesa WorkflowStepCompleted.
        El orden de la secuencia se basa en occurred_at (no en orden de llegada).
        """
        if event.event_type != "WorkflowStepCompleted":
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "process_mining", event.event_id):
                return

            workflow_type = await self._resolve_workflow_type(event, session)
            expediente_id = event.payload.get("expediente_id") or event.aggregate_id
            step_name = event.payload.get("step_name", "unknown")
            duration_seconds = float(event.payload.get("duration_seconds", 0))

            # Obtener todos los steps de este expediente ordenados por occurred_at
            # para reconstruir el path completo (QG-B06: Process Replay Determinism)
            all_steps_result = await session.execute(
                select(DomainEvent)
                .where(DomainEvent.event_type == "WorkflowStepCompleted")
                .where(DomainEvent.aggregate_id == expediente_id)
                .order_by(DomainEvent.occurred_at.asc(), DomainEvent.event_id.asc())
            )
            all_steps = all_steps_result.scalars().all()

            # Construir la secuencia canónica ordenada por occurred_at
            sequence_parts = [s.payload.get("step_name", "?") for s in all_steps]
            step_sequence = "->".join(sequence_parts)

            # Detectar rework: pasos que aparecen más de una vez
            seen = {}
            rework_in_path = 0
            for s in sequence_parts:
                seen[s] = seen.get(s, 0) + 1
                if seen[s] > 1:
                    rework_in_path += 1

            # path_id = hash determinista de (workflow_type + step_sequence)
            path_id = hashlib.sha256(f"{workflow_type}:{step_sequence}".encode()).hexdigest()

            conformance = 1.0 if rework_in_path == 0 else max(0.0, 1.0 - (rework_in_path / len(sequence_parts)))

            result = await session.execute(
                select(AnalyticsProcessMining).where(AnalyticsProcessMining.path_id == path_id)
            )
            path = result.scalars().first()

            if not path:
                path = AnalyticsProcessMining(
                    path_id=path_id,
                    workflow_type=workflow_type,
                    step_sequence=step_sequence,
                    path_frequency=0,
                    duration_seconds=0.0,
                    rework_count=0,
                    conformance_score=conformance,
                    first_seen_at=event.occurred_at
                )
                session.add(path)

            path.path_frequency += 1
            path.duration_seconds += duration_seconds
            path.rework_count += rework_in_path
            path.conformance_score = conformance
            path.last_seen_at = event.occurred_at
            path.step_sequence = step_sequence  # Actualizar por si el path creció

            await session.commit()

    async def _process_financial_metrics(self, event: DomainEvent):
        """
        Actualiza la proyección de Financial Intelligence.
        Procesa ExpedienteCompleted (revenue) y TaskCompleted (active_time → labor_cost).
        Principio: solo active_time genera costo laboral (QG-B07: Financial Determinism).
        """
        if event.event_type not in ["ExpedienteCompleted", "TaskCompleted"]:
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "financial_metrics", event.event_id):
                return

            date_str = event.occurred_at.strftime("%Y-%m-%d")
            workflow_type = await self._resolve_workflow_type(event, session)
            user_role = event.payload.get("user_role", "DEFAULT")
            currency = event.payload.get("currency", "UYU")

            event_date = event.occurred_at.date()

            # Obtener tasa de costo por hora del rol (con fallback a DEFAULT y temporal lookup)
            from sqlalchemy import or_, and_
            rate_result = await session.execute(
                select(OperationalCostRate)
                .where(OperationalCostRate.role == user_role)
                .where(OperationalCostRate.currency == currency)
                .where(OperationalCostRate.effective_from <= event_date)
                .where(or_(OperationalCostRate.effective_to.is_(None), OperationalCostRate.effective_to >= event_date))
                .order_by(OperationalCostRate.effective_from.desc())
                .limit(1)
            )
            rate_row = rate_result.scalars().first()
            if not rate_row:
                # Fallback a DEFAULT
                rate_result = await session.execute(
                    select(OperationalCostRate)
                    .where(OperationalCostRate.role == "DEFAULT")
                    .where(OperationalCostRate.effective_from <= event_date)
                    .where(or_(OperationalCostRate.effective_to.is_(None), OperationalCostRate.effective_to >= event_date))
                    .order_by(OperationalCostRate.effective_from.desc())
                    .limit(1)
                )
                rate_row = rate_result.scalars().first()

            cost_per_hour = rate_row.cost_per_hour if rate_row else 15.0
            
            rate_id = rate_row.id if rate_row else None
            rate_value = cost_per_hour
            rate_currency = rate_row.currency if rate_row else currency
            rate_from = rate_row.effective_from if rate_row else None
            rate_to = rate_row.effective_to if rate_row else None

            hash_input = f"{rate_id}:{rate_value}:{rate_currency}:{rate_from}:{rate_to}"
            rate_snapshot_hash = hashlib.sha256(hash_input.encode()).hexdigest()

            # Cargar o crear proyección financiera por evento
            result = await session.execute(
                select(AnalyticsFinancialMetric)
                .where(AnalyticsFinancialMetric.event_id == event.event_id)
            )
            metric = result.scalars().first()
            if not metric:
                metric = AnalyticsFinancialMetric(
                    event_id=event.event_id,
                    date_ref=date_str,
                    workflow_type=workflow_type,
                    user_role=user_role,
                    revenue=0.0,
                    currency=currency,
                    active_time_seconds=0.0,
                    labor_cost=0.0,
                    cost_to_serve=0.0,
                    rate_id=rate_id,
                    rate_value=rate_value,
                    rate_currency=rate_currency,
                    rate_effective_from=rate_from,
                    rate_effective_to=rate_to,
                    rate_snapshot_hash=rate_snapshot_hash
                )
                session.add(metric)

            if event.event_type == "ExpedienteCompleted":
                revenue_amount = float(event.payload.get("revenue", 0.0))
                metric.revenue = revenue_amount

            elif event.event_type == "TaskCompleted":
                active_s = float(event.payload.get("active_time_seconds", 0.0))
                metric.active_time_seconds = active_s
                # labor_cost = active_time_hours × cost_per_hour (QG-B07)
                metric.labor_cost = (active_s / 3600.0) * cost_per_hour
                metric.cost_to_serve = metric.labor_cost

            # Recalcular métricas derivadas
            if metric.revenue > 0:
                metric.contribution = metric.revenue - metric.cost_to_serve
                metric.profit_margin = metric.contribution / metric.revenue
            else:
                metric.contribution = -metric.cost_to_serve
                metric.profit_margin = None  # NULL: sin base económica (QG-B09)

            active_hours = metric.active_time_seconds / 3600.0
            if active_hours > 0:
                metric.revenue_per_hour = metric.revenue / active_hours
                metric.contribution_per_hour = (metric.contribution or 0) / active_hours
            else:
                metric.revenue_per_hour = None
                metric.contribution_per_hour = None

            await session.commit()

    async def _process_customer_metrics(self, event: DomainEvent):
        """
        Actualiza la proyección de Customer Intelligence.
        Procesa ExpedienteCreated y ExpedienteCompleted.
        """
        if event.event_type not in ["ExpedienteCreated", "ExpedienteCompleted", "TaskCompleted"]:
            return

        customer_id = event.payload.get("customer_id") or event.payload.get("cliente_id")
        if not customer_id:
            return

        async with async_session_maker() as session:
            if not await self._check_and_mark_processed(session, "customer_metrics", event.event_id):
                return

            result = await session.execute(
                select(AnalyticsCustomerMetric)
                .where(AnalyticsCustomerMetric.customer_id == str(customer_id))
            )
            customer = result.scalars().first()
            if not customer:
                customer = AnalyticsCustomerMetric(
                    customer_id=str(customer_id),
                    total_expedientes=0,
                    frequency_per_year=0.0,
                    customer_total_revenue=0.0,
                    total_active_time_seconds=0.0,
                    total_labor_cost=0.0,
                )
                session.add(customer)

            event_date = event.occurred_at.date()

            if event.event_type == "ExpedienteCreated":
                customer.total_expedientes += 1
                if not customer.first_activity_date:
                    customer.first_activity_date = event_date
                customer.last_activity_date = event_date

            elif event.event_type == "ExpedienteCompleted":
                revenue = float(event.payload.get("revenue", 0.0))
                customer.customer_total_revenue += revenue
                customer.last_activity_date = event_date

            elif event.event_type == "TaskCompleted":
                active_s = float(event.payload.get("active_time_seconds", 0.0))
                cost_per_hour = 15.0  # Simplificado para customer (sin rol aquí)
                customer.total_active_time_seconds += active_s
                customer.total_labor_cost += (active_s / 3600.0) * cost_per_hour

            # Recalcular profitability y frequency
            customer.profitability = customer.customer_total_revenue - customer.total_labor_cost

            if customer.first_activity_date and customer.last_activity_date:
                days = (customer.last_activity_date - customer.first_activity_date).days
                years = max(days / 365.0, 1 / 365.0)  # mínimo 1 día
                customer.frequency_per_year = customer.total_expedientes / years

            await session.commit()

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────

    async def _resolve_workflow_type(self, event: DomainEvent, session: AsyncSession) -> str:
        """Extrae workflow_type del payload o lo resuelve desde el Expediente."""
        workflow_type = event.payload.get("workflow_type")
        if not workflow_type and event.payload.get("expediente_id"):
            from app.models.core import Expediente
            from uuid import UUID
            try:
                exp_id = event.payload.get("expediente_id")
                res = await session.execute(
                    select(Expediente).where(Expediente.id_expediente == UUID(exp_id))
                )
                exp = res.scalar_one_or_none()
                if exp:
                    workflow_type = exp.tipo_tramite
            except Exception:
                pass
        return workflow_type or "unknown"
