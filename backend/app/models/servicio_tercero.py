from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Float, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.models.base import Base

class TipoServicio(str, enum.Enum):
    GESTION_DOCUMENTAL = "gestion_documental"
    ASESORIA_LEGAL = "asesoria_legal"
    REPRESENTACION = "representacion"
    DILIGENCIAS = "diligencias"
    CERTIFICACIONES = "certificaciones"
    PERITAJE = "peritaje"
    CONSULTORIA = "consultoria"
    OUTSOURCING = "outsourcing"
    OTRO = "otro"

class EstadoServicio(str, enum.Enum):
    SOLICITADO = "solicitado"
    EN_PROCESO = "en_proceso"
    EN_REVISION = "en_revision"
    COMPLETADO = "completado"
    FACTURADO = "facturado"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"

class NivelAcceso(str, enum.Enum):
    COMPLETO = "completo"
    LIMITADO = "limitado"
    SOLO_RESULTADO = "solo_resultado"

class ServicioTercero(Base):
    __tablename__ = "servicios_terceros"
    
    id_servicio = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Datos del servicio
    nombre = Column(String(200), nullable=False)
    descripcion = Column(String(500), nullable=True)
    tipo = Column(String(30), nullable=False, default=TipoServicio.GESTION_DOCUMENTAL)
    
    # Cliente (tercero)
    id_cliente = Column(UUID(as_uuid=True), ForeignKey("clientes.id_cliente"), nullable=False)
    
    # Expediente asociado (opcional)
    id_expediente = Column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente"), nullable=True)
    
    # Responsable interno
    id_responsable = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    
    # Estado y acceso
    estado = Column(String(20), default=EstadoServicio.SOLICITADO)
    nivel_acceso = Column(String(20), default=NivelAcceso.LIMITADO)
    
    # Fechas importantes
    fecha_solicitud = Column(DateTime, default=datetime.utcnow)
    fecha_inicio = Column(DateTime, nullable=True)
    fecha_compromiso = Column(DateTime, nullable=True)
    fecha_completado = Column(DateTime, nullable=True)
    
    # Presupuesto y facturación (en UI para Uruguay)
    presupuesto_ui = Column(Float, nullable=True)
    presupuesto_pesos = Column(Float, nullable=True)
    moneda = Column(String(10), default="UYU")
    facturado = Column(Boolean, default=False)
    id_factura = Column(UUID(as_uuid=True), ForeignKey("facturas.id_factura"), nullable=True)
    
    # Metadatos
    metadatos = Column(JSONB, default={})
    
    # Configuración de visibilidad
    compartir_documentos = Column(Boolean, default=True)
    compartir_tareas = Column(Boolean, default=True)
    compartir_workflow = Column(Boolean, default=False)
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    
    # Relaciones
    cliente = relationship("Cliente", foreign_keys=[id_cliente])
    expediente = relationship("Expediente", foreign_keys=[id_expediente])
    responsable = relationship("Usuario", foreign_keys=[id_responsable])
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    factura = relationship("Factura", foreign_keys=[id_factura], back_populates="servicios_terceros")
    accesos = relationship("AccesoTercero", back_populates="servicio")
    
    # Índices
    __table_args__ = (
        Index('idx_servicios_cliente', 'id_cliente'),
        Index('idx_servicios_estado', 'estado'),
        Index('idx_servicios_tipo', 'tipo'),
        Index('idx_servicios_fecha_compromiso', 'fecha_compromiso'),
    )
    
    @property
    def dias_transcurridos(self) -> int:
        if self.fecha_completado:
            return (self.fecha_completado - self.fecha_solicitud).days
        return (datetime.utcnow() - self.fecha_solicitud).days
    
    @property
    def esta_vencido(self) -> bool:
        if self.fecha_compromiso and self.estado not in [EstadoServicio.COMPLETADO, EstadoServicio.ENTREGADO]:
            return datetime.utcnow() > self.fecha_compromiso
        return False
