import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import String, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class TipoDocumento(Base):
    __tablename__ = "tipos_documento"

    id_tipo_doc: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255))
    
    # Relationships
    documentos = relationship("Documento", back_populates="tipo_documento")
    plantillas = relationship("Plantilla", back_populates="tipo_documento")


class Plantilla(Base):
    __tablename__ = "plantillas"

    id_plantilla: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_tipo_doc: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tipos_documento.id_tipo_doc"))
    url_plantilla: Mapped[str] = mapped_column(String(1024))
    
    # Relationships
    tipo_documento = relationship("TipoDocumento", back_populates="plantillas")


class Documento(Base):
    __tablename__ = "documentos"

    id_documento: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente", ondelete="CASCADE"), index=True)
    id_tarea: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("tareas.id_tarea", ondelete="SET NULL"), nullable=True, index=True)
    id_tipo_doc: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tipos_documento.id_tipo_doc"))
    id_creador: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"))
    
    estado_validacion: Mapped[str] = mapped_column(String(50), default="Pendiente")
    nombre_archivo: Mapped[str] = mapped_column(String(255))
    metadata_documento: Mapped[Dict[str, Any]] = mapped_column(JSON().with_variant(JSONB, 'postgresql'), default=dict)
    
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    fecha_actualizacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tipo_documento = relationship("TipoDocumento", back_populates="documentos")
    versiones = relationship("VersionDocumento", back_populates="documento", cascade="all, delete-orphan", order_by="desc(VersionDocumento.numero_version)", lazy="selectin")


class VersionDocumento(Base):
    __tablename__ = "versiones_documento"

    id_version: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_documento: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documentos.id_documento", ondelete="CASCADE"), index=True)
    id_creador: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"))
    
    numero_version: Mapped[int] = mapped_column(Integer, default=1)
    url_archivo: Mapped[str] = mapped_column(String(1024))
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    hash_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    documento = relationship("Documento", back_populates="versiones")
