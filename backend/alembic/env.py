import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.models.base import Base
# Importar todos los modelos para que Alembic pueda detectar sus metadatos
from app.models.core import *
from app.models.operation import *
from app.models.documentation import *
from app.models.property import *
from app.models.finance import *
from app.models.governance import *
# Analytics models (B1–B3)
from app.analytics.domain.events import DomainEvent
from app.analytics.projections.daily_metrics import AnalyticsDailyMetric
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric
from app.analytics.projections.checkpoints import ProjectionCheckpoint
from app.analytics.projections.sla_metrics import AnalyticsSlaMetric
from app.analytics.projections.workload_metrics import AnalyticsWorkloadMetric
from app.analytics.projections.process_mining import AnalyticsProcessMining
from app.analytics.projections.financial_metrics import AnalyticsFinancialMetric, OperationalCostRate
from app.analytics.projections.customer_metrics import AnalyticsCustomerMetric
from app.analytics.domain.metric_version import MetricVersion
from app.analytics.projections.baselines import AnalyticsBaseline
from app.analytics.projections.sla_predictions import AnalyticsSlaPrediction
from app.analytics.forecasting.models import ForecastDefinition, ForecastSnapshot

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
