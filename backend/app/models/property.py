import uuid
from typing import Optional

from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Bien(Base):
    __tablename__ = "bienes"

    id_bien: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tipo_bien: Mapped[str] = mapped_column(String(100))  # Inmueble, Automotor, etc.
    identificacion: Mapped[str] = mapped_column(String(255))  # Nomenclatura, Matricula, Dominio
    ubicacion: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)


class RelacionExpedienteBien(Base):
    __tablename__ = "relacion_expediente_bien"

    id_expediente: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("expedientes.id_expediente"), primary_key=True)
    id_bien: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("bienes.id_bien"), primary_key=True)
    
    rol_bien: Mapped[str] = mapped_column(String(100), primary_key=True)  # Ej: "Objeto de venta", "Bien a suceder"
