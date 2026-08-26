from sqlalchemy import Column, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.models.base import Base

class AccesoTercero(Base):
    """
    Modelo de Acceso de Terceros
    Controla qué información puede ver el tercero
    """
    __tablename__ = "accesos_terceros"
    
    id_acceso = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_servicio = Column(UUID(as_uuid=True), ForeignKey("servicios_terceros.id_servicio"), nullable=False)
    id_usuario_tercero = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)  # Usuario del tercero
    
    # Permisos específicos
    puede_ver_expediente = Column(Boolean, default=False)
    puede_ver_documentos = Column(Boolean, default=True)
    puede_ver_tareas = Column(Boolean, default=True)
    puede_ver_workflow = Column(Boolean, default=False)
    puede_subir_documentos = Column(Boolean, default=True)
    puede_comentar = Column(Boolean, default=True)
    puede_descargar = Column(Boolean, default=True)
    
    # Restricciones
    documentos_visibles = Column(JSONB, default=list)  # IDs de documentos visibles
    tareas_visibles = Column(JSONB, default=list)  # IDs de tareas visibles
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    
    # Relaciones
    servicio = relationship("ServicioTercero", back_populates="accesos")
    usuario_tercero = relationship("Usuario", foreign_keys=[id_usuario_tercero])
