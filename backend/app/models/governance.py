import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CustomJSON


class Auditoria(Base):
    """Log inmutable del sistema (Quién hizo qué)."""
    __tablename__ = "auditoria"

    id_auditoria: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_usuario: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=True)
    
    accion: Mapped[str] = mapped_column(String(255))
    contexto: Mapped[Optional[Dict[str, Any]]] = mapped_column(CustomJSON, nullable=True)  # IP, User-Agent, etc.
    fecha: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Rol(Base):
    __tablename__ = "roles"

    id_rol: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)


class Permiso(Base):
    __tablename__ = "permisos"

    id_permiso: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)


class RolPermiso(Base):
    __tablename__ = "rol_permiso"

    id_rol: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id_rol"), primary_key=True)
    id_permiso: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("permisos.id_permiso"), primary_key=True)
