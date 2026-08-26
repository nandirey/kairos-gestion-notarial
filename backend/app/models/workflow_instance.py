from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.models.base import Base, CustomJSON

class WorkflowInstance(Base):
    """
    Instancia de un workflow en ejecución
    """
    __tablename__ = "workflow_instances"
    
    id_workflow_instance = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Versión congelada al inicio
    compiled_workflow_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("compiled_workflows.id"), 
        nullable=False, 
        index=True
    )
    
    # Relación con expediente
    expediente_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("expedientes.id_expediente"), 
        nullable=True, 
        index=True
    )
    
    # Estado actual
    current_step_id = Column(String(50), nullable=True)
    status = Column(String(20), nullable=False, default="STARTED")
    
    # Variables del workflow
    variables = Column(CustomJSON, nullable=False, default=dict)
    
    # Legacy - para migración gradual
    paso_actual_orden = Column(Integer, nullable=True)
    
    # Auditoría
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    
    # Relaciones
    compiled_workflow = relationship("CompiledWorkflow", foreign_keys=[compiled_workflow_id], back_populates="instances")
    expediente = relationship("Expediente", foreign_keys=[expediente_id])
    
    __table_args__ = (
        Index('idx_workflow_instances_status', 'status'),
        Index('idx_workflow_instances_expediente', 'expediente_id'),
        Index('idx_workflow_instances_compiled', 'compiled_workflow_id'),
    )
