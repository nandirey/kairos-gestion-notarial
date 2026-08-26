from sqlalchemy import Column, String, DateTime, Enum, Boolean, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime, timezone
import uuid
import enum
from typing import Optional
from app.models.base import Base

class TipoDocumento(str, enum.Enum):
    DNI = "DNI"
    PASAPORTE = "PASAPORTE"
    CUIT = "CUIT"
    CUIL = "CUIL"
    LE = "LE"  # Libreta de Enrolamiento
    LC = "LC"  # Libreta Cívica
    CI = "CI"  # Cédula de Identidad (extranjeros)

class TipoPersona(str, enum.Enum):
    FISICA = "fisica"
    JURIDICA = "juridica"

class Cliente(Base):
    __tablename__ = "clientes"
    
    # Identificador
    id_cliente: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    
    # Datos personales
    tipo_persona: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default=TipoPersona.FISICA
    )
    
    # Para personas físicas
    nombre: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    apellido: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    
    # Para personas jurídicas (razón social)
    razon_social: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True
    )
    
    # Identificación
    tipo_documento: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )
    numero_documento: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
        index=True
    )
    
    # Datos de contacto
    email: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True
    )
    telefono: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True
    )
    telefono_alternativo: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True
    )
    
    # Dirección
    direccion: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True
    )
    localidad: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    departamento: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    codigo_postal: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True
    )
    pais: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Argentina"
    )
    
    # Datos adicionales (notariales)
    fecha_nacimiento: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )
    nacionalidad: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    estado_civil: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True
    )
    profesion: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    
    # Datos bancarios (opcional)
    banco: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    cbu: Mapped[Optional[str]] = mapped_column(
        String(22),
        nullable=True
    )
    
    # Metadatos flexibles
    metadata_cliente: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        default={}
    )
    
    # Auditoría
    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )
    fecha_actualizacion: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        onupdate=datetime.utcnow
    )
    id_usuario_creador: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id_usuario"),
        nullable=False
    )
    
    # Relaciones
    expedientes = relationship("Expediente", back_populates="cliente")
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    
    # Índices
    __table_args__ = (
        Index('idx_clientes_nombre_apellido', 'nombre', 'apellido'),
        Index('idx_clientes_numero_documento', 'numero_documento'),
        Index('idx_clientes_email', 'email'),
    )
    
    @property
    def nombre_completo(self) -> str:
        """Retorna el nombre completo del cliente"""
        if self.tipo_persona == "juridica":
            return self.razon_social or f"{self.nombre} {self.apellido}"
        return f"{self.nombre} {self.apellido}"
