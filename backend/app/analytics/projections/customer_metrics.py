from sqlalchemy import Column, String, Integer, Float, DateTime, Date
from sqlalchemy.sql import func
from app.models.base import Base


class AnalyticsCustomerMetric(Base):
    """
    Proyección de Customer Intelligence.
    Agrega métricas de negocio por cliente (customer_id).

    Principios de nomenclatura (ADR B3 User Review):
    - 'customer_total_revenue' = Ingreso histórico real (no LTV).
    - 'estimated_ltv' queda reservado para una etapa posterior con suficiente histórico.
    - 'customer_revenue_concentration' se calcula en endpoint, no aquí (requiere el total global).
    """
    __tablename__ = "analytics_customer_metrics"

    # El cliente es la PK de esta proyección
    customer_id = Column(String(36), primary_key=True)

    # Actividad
    total_expedientes = Column(Integer, default=0, nullable=False)
    frequency_per_year = Column(Float, default=0.0, nullable=False)   # Expedientes promedio por año

    # Ingresos históricos (NO es LTV estimado)
    customer_total_revenue = Column(Float, default=0.0, nullable=False)
    currency = Column(String(3), nullable=False, default="UYU")

    # Recencia
    first_activity_date = Column(Date, nullable=True)
    last_activity_date = Column(Date, nullable=True)

    # Rentabilidad del cliente
    total_active_time_seconds = Column(Float, default=0.0, nullable=False)
    total_labor_cost = Column(Float, default=0.0, nullable=False)
    profitability = Column(Float, nullable=True)   # customer_total_revenue - total_labor_cost

    # Auditoría
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
