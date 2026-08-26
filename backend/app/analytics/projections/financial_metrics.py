from sqlalchemy import Column, String, Integer, Float, DateTime, Date, UniqueConstraint
from sqlalchemy.sql import func
from app.models.base import Base


class OperationalCostRate(Base):
    """
    Tabla paramétrica de tasas de costo operativo por rol.
    Permite calcular el Cost-to-Serve usando el active_time_seconds de cada tarea.

    Principio B3: Solo el active_time genera costo laboral.
    waiting_time y queue_time son métricas operacionales (cuellos de botella), no de costo.

    Ejemplo:
        role=ESCRIBANO,       cost_per_hour=35.0, currency=UYU
        role=ADMINISTRATIVO,  cost_per_hour=15.0, currency=UYU
        role=DEFAULT,         cost_per_hour=15.0, currency=UYU  ← fallback
    """
    __tablename__ = "operational_cost_rates"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Rol del operador (puede ser "DEFAULT" como fallback global)
    role = Column(String(50), nullable=False, index=True)

    cost_per_hour = Column(Float, nullable=False)

    # Contexto monetario (QG-B08: Currency Safety)
    currency = Column(String(3), nullable=False, default="UYU")  # ISO 4217

    # Vigencia de la tasa (soporte para cambios históricos)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)  # NULL = vigente actualmente

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AnalyticsFinancialMetric(Base):
    """
    Proyección de Financial Intelligence.
    Agrega métricas financieras por workflow_type / user_role / date_ref.

    Principios:
    - profit_margin = NULL si revenue = 0 (ausencia de base económica, no 0% de margen).
    - Todos los campos monetarios tienen su currency asociada.
    - No se mezclan monedas distintas (QG-B08).
    """
    __tablename__ = "analytics_financial_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(100), nullable=False, unique=True, index=True)

    date_ref = Column(String(10), nullable=False, index=True)       # YYYY-MM-DD
    workflow_type = Column(String(100), nullable=False, index=True)
    user_role = Column(String(50), nullable=True)                   # NULL = agregado total

    # Ingresos
    revenue = Column(Float, default=0.0, nullable=False)
    currency = Column(String(3), nullable=False, default="UYU")

    # Tiempo operacional (segundos)
    active_time_seconds = Column(Float, default=0.0, nullable=False)

    # Costo laboral = active_time × cost_rate_per_hour
    labor_cost = Column(Float, default=0.0, nullable=False)
    cost_to_serve = Column(Float, default=0.0, nullable=False)      # Puede incluir otros costos en el futuro

    # Datos de Tarifa (Snapshot determinístico)
    rate_id = Column(Integer, nullable=True)
    rate_value = Column(Float, nullable=True)
    rate_currency = Column(String(3), nullable=True)
    rate_effective_from = Column(Date, nullable=True)
    rate_effective_to = Column(Date, nullable=True)
    rate_snapshot_hash = Column(String(64), nullable=True)

    # Contribución y margen (para este evento individual o agregado en motor)
    contribution = Column(Float, nullable=True)                     # revenue - cost_to_serve
    profit_margin = Column(Float, nullable=True)                    # NULL si revenue = 0 (QG: no confundir con 0%)

    # Eficiencia económica
    revenue_per_hour = Column(Float, nullable=True)                 # revenue / (active_time / 3600)
    contribution_per_hour = Column(Float, nullable=True)

    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("event_id", name="uq_financial_metric_event"),
    )
