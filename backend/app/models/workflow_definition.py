from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.models.base import Base, CustomJSON

class WorkflowDefinition(Base):
    """
    Definición de Workflow (lo que el usuario configura)
    Almacena el JSON completo del workflow
    """
    __tablename__ = "workflow_definitions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Datos básicos
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    version = Column(Integer, nullable=False, default=1)
    
    # El JSON que sale del Protocol Studio
    definition = Column(CustomJSON, nullable=False)
    
    # Estado
    activo = Column(Boolean, nullable=False, default=True)
    es_ultima_version = Column(Boolean, nullable=False, default=True)
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False)
    notas_version = Column(Text, nullable=True)
    
    # Relaciones
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    compiled = relationship("CompiledWorkflow", back_populates="definition", uselist=False)
    
    # Índices
    __table_args__ = (
        Index('idx_workflow_definitions_nombre', 'nombre'),
        Index('idx_workflow_definitions_version', 'version'),
        Index('idx_workflow_definitions_activo', 'activo'),
        Index('idx_workflow_definitions_ultima_version', 'es_ultima_version'),
        Index('idx_workflow_definitions_nombre_activo', 'nombre', 'activo'),
    )

    @property
    def pasos(self):
        if self.definition and isinstance(self.definition, dict):
            return self.definition.get("pasos", [])
        return []


class CompiledWorkflow(Base):
    """
    Workflow compilado y validado (lo que ejecuta el Engine)
    """
    __tablename__ = "compiled_workflows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relación con la definición
    definition_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=False)
    
    # Datos compilados
    compiled_data = Column(CustomJSON, nullable=False)  # CompiledWorkflow serializado
    
    # Metadata de compilación
    compiled_at = Column(DateTime, default=datetime.utcnow)
    compiled_by = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    validation_errors = Column(CustomJSON, nullable=True)  # Si falló la compilación
    is_valid = Column(Boolean, nullable=False, default=True)
    
    # Relaciones
    definition = relationship("WorkflowDefinition", back_populates="compiled")
    instances = relationship("WorkflowInstance", back_populates="compiled_workflow", primaryjoin="CompiledWorkflow.id == WorkflowInstance.compiled_workflow_id")
    compiled_by_user = relationship("Usuario", foreign_keys=[compiled_by])
    
    # Índices
    __table_args__ = (
        Index('idx_compiled_workflows_definition', 'definition_id'),
        Index('idx_compiled_workflows_valid', 'is_valid'),
        Index('idx_compiled_workflows_definition_valid', 'definition_id', 'is_valid'),
    )
