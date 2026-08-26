from sqlalchemy import Column, Integer, String, Text, Date, DateTime, JSON
from sqlalchemy.sql import func
from app.models.base import Base

class MetricVersion(Base):
    """
    Registro inmutable de la versión y definición de una métrica.
    Permite auditar por qué se calculó de cierta forma en el pasado.
    """
    __tablename__ = "analytics_metric_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    metric_name = Column(String(100), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    
    # Integridad inmutable del contrato de la métrica
    # SHA-256(formula + source + aggregation + JSON(dimensions))
    definition_hash = Column(String(64), nullable=False)
    
    formula_description = Column(Text, nullable=False)
    source_projection = Column(String(100), nullable=False)
    aggregation = Column(String(20), nullable=False)
    dimensions = Column(JSON, nullable=False)  # ej: ["workflow_type", "date_ref"]
    unit = Column(String(30), nullable=False)  # "UYU/h", "percentage", "seconds"
    
    status = Column(String(20), default="active")  # active | deprecated
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    
    created_by = Column(String(100), nullable=True)  # sistema o usuario
    created_at = Column(DateTime(timezone=True), server_default=func.now())
