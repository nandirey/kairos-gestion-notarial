import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CustomJSON

class Persona(Base):
    __tablename__ = "personas"

    id_persona: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tipo_persona: Mapped[str] = mapped_column(String(50))  # Fisica o Juridica
    nombre_razon_social: Mapped[str] = mapped_column(String(255))
    identificacion: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    
    datos_contacto: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    datos_fiscales: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    
    # Relacion
    partes_expediente: Mapped[List["ParteExpediente"]] = relationship(back_populates="persona")


class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255))
    apellido: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(50), default="EMPLEADO")
    permisos: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    verificado: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    fecha_ultimo_acceso: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    id_usuario_creador: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    telefono: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    cargo: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    especialidad: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    foto_perfil: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    preferencias_notificacion: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)

    # Relaciones de asignación
    creador = relationship("Usuario", remote_side=[id_usuario])
    expedientes_responsable: Mapped[List["Expediente"]] = relationship(
        "Expediente", foreign_keys="Expediente.id_responsable", back_populates="responsable"
    )
    expedientes_asignados: Mapped[List["Expediente"]] = relationship(
        "Expediente", foreign_keys="Expediente.id_usuario_asignador", back_populates="asignador"
    )
    profesional_perfil = relationship("Profesional", foreign_keys="Profesional.id_usuario", back_populates="usuario", uselist=False)

class Expediente(Base):
    __tablename__ = "expedientes"

    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    codigo_exp: Mapped[str] = mapped_column(String(50), unique=True, index=True)  # Ej: EXP-2026-000001
    
    # Foreign Keys (a resolverse cuando se creen en operation.py)
    id_workflow: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("workflows.id_workflow"), nullable=True) # Legacy
    id_estado_actual: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado"), nullable=True) # Legacy
    id_cliente: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("clientes.id_cliente"), nullable=True)
    
    # 🔥 Vinculación al protocolo
    id_protocolo: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("protocolos.id_protocolo"), nullable=True, index=True)
    version_protocolo: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Vinculación con Workflow Engine
    id_workflow_instance: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("workflow_instances.id_workflow_instance"), nullable=True, index=True)
    
    # Estado actual del workflow
    paso_actual_orden: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=1)
    estado_actual: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Historial de pasos transitados
    historial_pasos: Mapped[Optional[list]] = mapped_column(CustomJSON, nullable=True, default=list)
    
    # 🔥 Nuevos campos para cancelación
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO")  # ACTIVO | CANCELADO | ANULADO
    motivo_cancelacion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    id_usuario_cancelador: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    
    # Usuarios asociados
    id_creador: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True) # Será NOT NULL en PostgreSQL, nullable=True en migracion temporal
    id_responsable: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True, index=True)
    
    # Datos de asignación
    fecha_asignacion: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    id_usuario_asignador: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    estado_asignacion: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")
    historial_asignaciones: Mapped[Optional[list]] = mapped_column(CustomJSON, nullable=True, default=list)
    prioridad_asignacion: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, default="normal")
    
    creador = relationship("Usuario", foreign_keys=[id_creador])
    responsable = relationship("Usuario", foreign_keys=[id_responsable], back_populates="expedientes_responsable")
    asignador = relationship("Usuario", foreign_keys=[id_usuario_asignador], back_populates="expedientes_asignados")
    usuario_cancelador = relationship("Usuario", foreign_keys=[id_usuario_cancelador])
    
    fecha_apertura: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    fecha_cierre: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    datos_especificos: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    
    # Relacion
    cliente: Mapped[Optional["Cliente"]] = relationship("Cliente", back_populates="expedientes")
    partes: Mapped[List["ParteExpediente"]] = relationship(back_populates="expediente")
    tareas = relationship("Tarea", back_populates="expediente")
    protocolo = relationship("Protocolo", foreign_keys=[id_protocolo], back_populates="expedientes")
    workflow_instance = relationship("WorkflowInstance", foreign_keys=[id_workflow_instance])

class ParteExpediente(Base):
    __tablename__ = "partes_expediente"

    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente"), primary_key=True)
    id_persona: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("personas.id_persona"), primary_key=True)
    rol_en_expediente: Mapped[str] = mapped_column(String(100), primary_key=True)  # Comprador, Vendedor, etc.

    expediente: Mapped["Expediente"] = relationship(back_populates="partes")
    persona: Mapped["Persona"] = relationship(back_populates="partes_expediente")
