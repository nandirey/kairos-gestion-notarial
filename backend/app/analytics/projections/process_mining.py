from sqlalchemy import Column, String, Integer, Float, DateTime, Text
from sqlalchemy.sql import func
from app.models.base import Base


class AnalyticsProcessMining(Base):
    """
    Proyección de Process Mining.
    Registra los caminos (paths) reales que siguen los expedientes,
    calculados a partir de la secuencia de WorkflowStepCompleted ordenada por occurred_at.

    Principio: El orden de la secuencia se basa en occurred_at (no en orden de llegada al Worker),
    garantizando determinismo ante desordenamientos de transporte (ADR-B05).
    """
    __tablename__ = "analytics_process_mining"

    # Identificador canónico del path (hash del step_sequence normalizado)
    path_id = Column(String(64), primary_key=True)

    # Tipo de workflow al que pertenece este camino
    workflow_type = Column(String(100), nullable=False, index=True)

    # Secuencia de pasos en texto, ej: "Recepción->Validación->Firma->Cierre"
    step_sequence = Column(Text, nullable=False)

    # Métricas del camino
    path_frequency = Column(Integer, default=0, nullable=False)       # Cantidad de expedientes que lo recorrieron
    duration_seconds = Column(Float, default=0.0, nullable=False)     # Duración total acumulada (para promedios)
    rework_count = Column(Integer, default=0, nullable=False)         # Cantidad total de pasos repetidos en este camino

    # Conformance: qué porcentaje de los expedientes con este path completó sin desvíos
    # Inicialmente calculado como 1.0 si no hay rework, o 0.0 < x < 1.0 si hay.
    conformance_score = Column(Float, default=1.0, nullable=False)

    # Rango temporal del camino
    first_seen_at = Column(DateTime(timezone=True), nullable=True)
    last_seen_at = Column(DateTime(timezone=True), nullable=True)

    # Auditoría
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
