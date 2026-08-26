from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from sqlalchemy import Index

from app.models.base import Base

class ParametroSistema(Base):
    """Parámetros de configuración del sistema (clave-valor)"""
    __tablename__ = "parametros_sistema"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clave = Column(String(100), nullable=False, unique=True)
    valor = Column(Text, nullable=False)
    tipo_dato = Column(String(20), nullable=False, default="string")  # string, int, float, bool, json
    descripcion = Column(String(200), nullable=True)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    id_usuario_actualizador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    
    usuario_actualizador = relationship("Usuario", foreign_keys=[id_usuario_actualizador])

class AuditoriaLog(Base):
    """Logs de auditoría del sistema"""
    __tablename__ = "auditoria_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_usuario = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    accion = Column(String(100), nullable=False)  # CREAR, ACTUALIZAR, ELIMINAR, CANCELAR, etc.
    modulo = Column(String(50), nullable=False)  # expedientes, aranceles, usuarios, workflows, etc.
    detalles = Column(JSON, nullable=True)  # Contexto de la acción (ej. { "expediente_id": "..." })
    ip = Column(String(50), nullable=True)
    fecha = Column(DateTime, default=datetime.utcnow)
    
    usuario = relationship("Usuario", foreign_keys=[id_usuario])

class Notificacion(Base):
    """Notificaciones del sistema para usuarios"""
    __tablename__ = "notificaciones"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    
    titulo = Column(String(200), nullable=False)
    mensaje = Column(Text, nullable=False)
    tipo = Column(String(20), nullable=False, default="INFO")  # INFO, SUCCESS, WARNING, ERROR
    
    leido = Column(Boolean, nullable=False, default=False)
    leido_en = Column(DateTime, nullable=True)
    
    referencia_id = Column(UUID(as_uuid=True), nullable=True)
    referencia_tipo = Column(String(50), nullable=True)  # expediente, tarea, factura, etc.
    
    accion_url = Column(String(500), nullable=True)
    
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    
    usuario = relationship("Usuario", foreign_keys=[usuario_id])
    
    __table_args__ = (
        Index('idx_notificaciones_usuario_leido', 'usuario_id', 'leido'),
        Index('idx_notificaciones_fecha', 'fecha_creacion'),
    )
