# backend/app/models/profesional.py
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Text, Enum, Integer, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.models.base import Base

class Especialidad(str, enum.Enum):
    """Especialidades notariales"""
    CIVIL = "civil"
    COMERCIAL = "comercial"
    FAMILIA = "familia"
    SUCESIONES = "sucesiones"
    INMOBILIARIO = "inmobiliario"
    SOCIETARIO = "societario"
    GENERAL = "general"

class EstadoProfesional(str, enum.Enum):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    VACACIONES = "vacaciones"
    LICENCIA = "licencia"

class Profesional(Base):
    """
    Modelo de Profesional (Escribano/Notario)
    Extiende la información del usuario con datos específicos de la profesión
    """
    __tablename__ = "profesionales"
    
    # Identificador
    id_profesional = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relación con Usuario (1:1)
    id_usuario = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False, unique=True)
    
    # Datos profesionales
    matricula = Column(String(50), nullable=False, unique=True)  # Matrícula del Colegio de Escribanos
    especialidad = Column(String(30), nullable=False, default=Especialidad.GENERAL)
    años_experiencia = Column(Integer, nullable=True)
    
    # Datos para facturación electrónica (DGI)
    ruc = Column(String(20), nullable=True)  # RUC del profesional (para CFE)
    certificado_dgi = Column(String(500), nullable=True)  # Ruta al certificado digital
    certificado_dgi_password = Column(String(200), nullable=True)  # Contraseña del certificado
    
    # Datos de contacto profesional
    telefono_profesional = Column(String(20), nullable=True)
    email_profesional = Column(String(100), nullable=True)
    direccion_profesional = Column(String(200), nullable=True)
    
    # Datos del estudio
    estudio_nombre = Column(String(200), nullable=True)
    estudio_direccion = Column(String(200), nullable=True)
    estudio_telefono = Column(String(20), nullable=True)
    estudio_email = Column(String(100), nullable=True)
    
    # Configuración
    estado = Column(String(20), default=EstadoProfesional.ACTIVO.value)
    carga_maxima = Column(Integer, default=15)  # Expedientes activos máximo
    notificaciones = Column(JSONB, default={
        "email": True,
        "sms": False,
        "push": True
    })
    
    # Horario laboral (JSON)
    horario = Column(JSONB, default={
        "lunes": {"inicio": "09:00", "fin": "18:00"},
        "martes": {"inicio": "09:00", "fin": "18:00"},
        "miercoles": {"inicio": "09:00", "fin": "18:00"},
        "jueves": {"inicio": "09:00", "fin": "18:00"},
        "viernes": {"inicio": "09:00", "fin": "18:00"},
        "sabado": {"inicio": None, "fin": None},
        "domingo": {"inicio": None, "fin": None}
    })
    
    # Auditoría
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, onupdate=datetime.utcnow)
    id_usuario_creador = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario"), nullable=False)
    
    # Relaciones
    usuario = relationship("Usuario", foreign_keys=[id_usuario], back_populates="profesional_perfil")
    usuario_creador = relationship("Usuario", foreign_keys=[id_usuario_creador])
    
    # Índices
    __table_args__ = (
        Index('idx_profesionales_matricula', 'matricula'),
        Index('idx_profesionales_ruc', 'ruc'),
        Index('idx_profesionales_estado', 'estado'),
    )
    
    @property
    def nombre_completo(self) -> str:
        """Retorna el nombre completo del profesional"""
        if self.usuario:
            return f"Escribano {self.usuario.nombre} {self.usuario.apellido}"
        return "Escribano"
    
    @property
    def tiene_certificado_dgi(self) -> bool:
        """Verifica si el profesional tiene certificado DGI configurado"""
        return bool(self.certificado_dgi and self.certificado_dgi_password)
