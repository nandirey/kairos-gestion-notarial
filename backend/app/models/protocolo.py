import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, CustomJSON

class Protocolo(Base):
    __tablename__ = "protocolos"
    
    id_protocolo = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # 🔥 Relación con arancel (FK directa)
    id_arancel = Column(
        UUID(as_uuid=True), 
        ForeignKey("catalogo_aranceles.id_arancel"),
        nullable=False,
        index=True
    )
    
    # Datos básicos
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    
    # 🔥 Versionado (Inmutable)
    version = Column(Integer, nullable=False, default=1)
    activo = Column(Boolean, nullable=False, default=True)
    es_ultima_version = Column(Boolean, nullable=False, default=True)
    
    # 🔥 Configuración del flujo (JSONB)
    pasos = Column(CustomJSON, nullable=False, default=list)
    
    # 🔥 Configuración adicional
    configuracion = Column(CustomJSON, nullable=True, default={
        "flujo": "lineal",  # lineal | condicional | paralelo
        "permite_reversa": False,
        "requiere_aprobacion": False
    })
    
    # Auditoría de cambios
    notas_version = Column(Text, nullable=True)
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False)
    
    # Relaciones
    arancel = relationship("CatalogoArancel", foreign_keys=[id_arancel], back_populates="protocolos")
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    expedientes = relationship("Expediente", foreign_keys="Expediente.id_protocolo", back_populates="protocolo")
    
    # Índices
    __table_args__ = (
        Index('idx_protocolos_arancel_version', 'id_arancel', 'version'),
        Index('idx_protocolos_activo', 'activo'),
        Index('idx_protocolos_ultima_version', 'es_ultima_version'),
    )
    
    @property
    def total_pasos(self) -> int:
        """Retorna el número de pasos del protocolo"""
        return len(self.pasos) if self.pasos else 0
    
    def get_paso_por_orden(self, orden: int) -> dict:
        """Obtiene un paso por su número de orden"""
        if not self.pasos:
            return None
        return next((p for p in self.pasos if p.get("orden") == orden), None)
    
    def get_siguiente_paso(self, orden_actual: int) -> dict:
        """Obtiene el siguiente paso según el orden"""
        return self.get_paso_por_orden(orden_actual + 1)
    
    def get_paso_anterior(self, orden_actual: int) -> dict:
        """Obtiene el paso anterior según el orden"""
        return self.get_paso_por_orden(orden_actual - 1)
