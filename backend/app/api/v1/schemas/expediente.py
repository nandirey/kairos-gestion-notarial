from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from datetime import datetime

class ParteExpedienteCreate(BaseModel):
    id_persona: UUID
    rol_en_expediente: str = Field(..., description="Ej: Comprador, Vendedor, Apoderado")

class ExpedienteCreate(BaseModel):
    tipo_tramite: str = Field(..., description="Ej: COMPRAVENTA, SUCESION")
    codigo_exp: str = Field(..., description="Código único del expediente")
    id_cliente: Optional[UUID] = Field(None, description="ID del cliente principal")
    datos_especificos: Optional[Dict[str, Any]] = None
    partes: List[ParteExpedienteCreate] = Field(default_factory=list)

class ExpedienteListItem(BaseModel):
    id_expediente: UUID
    codigo_exp: str
    id_workflow: Optional[UUID] = None
    id_estado_actual: Optional[UUID] = None
    
    id_protocolo: Optional[UUID] = None
    version_protocolo: Optional[int] = None
    paso_actual_orden: Optional[int] = None
    estado_actual: Optional[str] = None
    
    fecha_apertura: datetime
    id_creador: Optional[UUID] = None
    id_responsable: Optional[UUID] = None
    id_cliente: Optional[UUID] = None
    datos_especificos: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(from_attributes=True)

class ParteExpedienteResponse(BaseModel):
    id_persona: UUID
    rol_en_expediente: str
    
    model_config = ConfigDict(from_attributes=True)

class ExpedienteResponse(BaseModel):
    id_expediente: UUID
    codigo_exp: str
    id_workflow: Optional[UUID] = None
    id_estado_actual: Optional[UUID] = None
    
    id_protocolo: Optional[UUID] = None
    version_protocolo: Optional[int] = None
    paso_actual_orden: Optional[int] = None
    estado_actual: Optional[str] = None
    
    fecha_apertura: datetime
    fecha_cierre: Optional[datetime] = None
    id_creador: Optional[UUID] = None
    id_responsable: Optional[UUID] = None
    id_cliente: Optional[UUID] = None
    datos_especificos: Optional[Dict[str, Any]] = None
    
    estado_asignacion: str = "pendiente"
    prioridad_asignacion: Optional[str] = "normal"
    fecha_asignacion: Optional[datetime] = None
    id_usuario_asignador: Optional[UUID] = None
    historial_asignaciones: Optional[List[Dict[str, Any]]] = None
    partes: List[ParteExpedienteResponse] = Field(default_factory=list)
    
    # Cancelacion
    estado: str = "ACTIVO"
    motivo_cancelacion: Optional[str] = None
    id_usuario_cancelador: Optional[UUID] = None
    
    model_config = ConfigDict(from_attributes=True)

class TransicionExpedienteCreate(BaseModel):
    # Ya no usamos id_nuevo_estado (UUID), sino el orden o nombre del paso
    orden_nuevo_paso: Optional[int] = Field(None, description="Orden del paso destino")
    nombre_nuevo_estado: Optional[str] = Field(None, description="Nombre del estado destino")
    
    usuario: str = Field(..., description="ID o nombre del usuario que ejecuta la acción")
    motivo: Optional[str] = Field(None, description="Motivo de la transición o bloqueo")
    observacion: Optional[str] = Field(None, description="Observaciones adicionales")
    accion: str = Field(..., description="Acción que dispara la transición (ej. APROBAR, RECHAZAR, AVANZAR)")

class AsignacionRequest(BaseModel):
    responsable_id: Optional[UUID] = Field(None, description="UUID del profesional a asignar")
    notas: Optional[str] = Field(None, description="Notas de la asignación")

class CargaProfesionalResponse(BaseModel):
    profesional_id: str
    nombre: str
    email: str
    expedientes_activos: int
    expedientes_completados_30d: int
    capacidad_recomendada: int
    porcentaje_carga: float
