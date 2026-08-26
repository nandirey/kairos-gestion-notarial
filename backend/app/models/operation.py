import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List

from sqlalchemy import String, DateTime, ForeignKey, Integer, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CustomJSON


class Workflow(Base):
    __tablename__ = "workflows"

    id_workflow: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255))
    version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=False)


class Estado(Base):
    __tablename__ = "estados"

    id_estado: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_workflow: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workflows.id_workflow"))
    nombre: Mapped[str] = mapped_column(String(255))
    descripcion: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    orden: Mapped[int] = mapped_column(Integer, default=0)
    tipo: Mapped[str] = mapped_column(String(20), default="proceso")  # inicio, proceso, fin
    
    # Configuración visual
    color: Mapped[str] = mapped_column(String(20), default="#3b82f6")
    icono: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Acciones en JSON (flexibles)
    acciones_entrada: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, default=list)
    acciones_salida: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, default=list)
    
    # SLA
    tiempo_espera_horas: Mapped[Optional[int]] = mapped_column(Integer, default=24)
    tiempo_maximo_horas: Mapped[Optional[int]] = mapped_column(Integer, default=72)
    
    sla_esperado_horas: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Legado, se puede mantener por compatibilidad
    
    plantillas_tareas = relationship("PlantillaTarea", back_populates="estado", cascade="all, delete-orphan", lazy="selectin")
    acciones_automaticas = relationship("AccionAutomatica", back_populates="estado", cascade="all, delete-orphan", lazy="selectin")

class AccionAutomatica(Base):
    __tablename__ = "acciones_automaticas"
    
    id_accion: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_estado: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado", ondelete="CASCADE"))
    
    tipo_accion: Mapped[str] = mapped_column(String(50))  # email, asignacion, webhook, tarea, etc.
    configuracion: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    condiciones: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    orden: Mapped[int] = mapped_column(Integer, default=0)

    estado = relationship("Estado", back_populates="acciones_automaticas")

class PlantillaTarea(Base):
    __tablename__ = "plantillas_tareas"

    id_plantilla: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_estado: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado", ondelete="CASCADE"), index=True)
    
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(String(500), nullable=False)
    tipo_tarea: Mapped[str] = mapped_column(String(50), nullable=False, default="general")
    prioridad: Mapped[str] = mapped_column(String(20), nullable=False, default="Media")
    
    es_automatica: Mapped[bool] = mapped_column(Boolean, default=False, doc="Se ejecuta sola o espera a que alguien la haga")
    requiere_aprobacion: Mapped[bool] = mapped_column(Boolean, default=False)
    
    estado = relationship("Estado", back_populates="plantillas_tareas")


class Transicion(Base):
    __tablename__ = "transiciones"

    id_transicion: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_estado_origen: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado"))
    id_estado_destino: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado"))
    
    nombre: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    descripcion: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Condiciones en JSON (Reemplaza reglas_avance)
    condiciones: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, default=dict)
    reglas_avance: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True) # Legacy
    
    # Tipos de transición
    tipo: Mapped[str] = mapped_column(String(20), default="manual")  # automatica, manual, condicional
    
    # Acciones asociadas a la transición
    acciones: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, default=list)
    
    orden: Mapped[int] = mapped_column(Integer, default=0)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)


class Tarea(Base):
    __tablename__ = "tareas"
    
    # Identificador
    id_tarea: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relaciones principales
    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente", ondelete="CASCADE"), nullable=False, index=True)
    id_estado: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("estados.id_estado"), nullable=False, index=True, doc="Representa el nodo del workflow donde se ejecuta esta tarea")
    id_responsable: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True, index=True)
    id_creador: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True, doc="Usuario que creó la tarea")
    
    # Datos de la tarea
    titulo: Mapped[str] = mapped_column(String(200), nullable=False, doc="Título corto de la tarea")
    descripcion: Mapped[str] = mapped_column(String(500), nullable=False, doc="Descripción detallada de la tarea")
    tipo_tarea: Mapped[str] = mapped_column(String(50), nullable=False, default="general", doc="Tipo de tarea: documentacion, revision, aprobacion, firma, pago, etc.")
    
    # Estado de la tarea
    estado_tarea: Mapped[str] = mapped_column(String(50), nullable=False, default="Pendiente", doc="Pendiente, En_Progreso, Completada, Bloqueada, Cancelada")
    prioridad: Mapped[str] = mapped_column(String(20), nullable=False, default="Media", doc="Baja, Media, Alta, Urgente")
    
    # Fechas clave para SLA y seguimiento
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, doc="Momento en que se creó la tarea")
    fecha_limite: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, doc="Fecha límite para completar la tarea (SLA)")
    fecha_inicio: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, doc="Fecha en que se comenzó a trabajar en la tarea")
    fecha_completada: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, doc="Fecha en que se completó la tarea")
    
    # Metadatos flexibles
    metadata_tarea: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True, doc="Metadatos flexibles: referencias a documentos, pagos, configuraciones, etc.")
    
    # Orden y agrupación
    orden: Mapped[int] = mapped_column(Integer, default=0, doc="Orden de visualización dentro del nodo")
    grupo: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Grupo lógico para agrupar tareas relacionadas")
    
    # Configuración de la tarea
    es_automatica: Mapped[bool] = mapped_column(Boolean, default=False, doc="Si es automática, se ejecuta sin intervención humana")
    requiere_aprobacion: Mapped[bool] = mapped_column(Boolean, default=False, doc="Si requiere aprobación de un superior")
    dependencias: Mapped[Optional[List[uuid.UUID]]] = mapped_column(CustomJSON, nullable=True, doc="Lista de IDs de tareas que deben completarse antes")
    
    # Relaciones SQLAlchemy
    expediente = relationship("Expediente", back_populates="tareas")
    estado = relationship("Estado")
    responsable = relationship("Usuario", foreign_keys=[id_responsable])
    creador = relationship("Usuario", foreign_keys=[id_creador])
    
    # Índices compuestos para consultas frecuentes
    __table_args__ = (
        Index('idx_tareas_expediente_estado', 'id_expediente', 'id_estado'),
        Index('idx_tareas_responsable_estado', 'id_responsable', 'estado_tarea'),
        Index('idx_tareas_fecha_limite', 'fecha_limite'),
    )


class Evento(Base):
    """Domain Events: Registro inmutable de hechos del dominio."""
    __tablename__ = "eventos"

    id_evento: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente"))
    id_actor: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    
    tipo_evento: Mapped[str] = mapped_column(String(255))  # Ej: ExpedienteCreado, DocumentoSubido
    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
