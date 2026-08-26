from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

from app.models.servicio_tercero import TipoServicio, EstadoServicio, NivelAcceso

class ServicioTerceroBase(BaseModel):
    nombre: str = Field(..., max_length=200)
    descripcion: Optional[str] = Field(None, max_length=500)
    tipo: TipoServicio = TipoServicio.GESTION_DOCUMENTAL
    id_cliente: UUID
    id_expediente: Optional[UUID] = None
    id_responsable: Optional[UUID] = None
    nivel_acceso: NivelAcceso = NivelAcceso.LIMITADO
    fecha_compromiso: Optional[datetime] = None
    presupuesto_ui: Optional[float] = None
    presupuesto_pesos: Optional[float] = None
    moneda: str = "UYU"
    compartir_documentos: bool = True
    compartir_tareas: bool = True
    compartir_workflow: bool = False
    metadatos: Dict[str, Any] = {}

class ServicioTerceroCreate(ServicioTerceroBase):
    pass

class ServicioTerceroUpdate(BaseModel):
    nombre: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = Field(None, max_length=500)
    estado: Optional[EstadoServicio] = None
    id_responsable: Optional[UUID] = None
    nivel_acceso: Optional[NivelAcceso] = None
    fecha_compromiso: Optional[datetime] = None
    presupuesto_ui: Optional[float] = None
    presupuesto_pesos: Optional[float] = None
    moneda: Optional[str] = None
    facturado: Optional[bool] = None
    id_factura: Optional[UUID] = None
    compartir_documentos: Optional[bool] = None
    compartir_tareas: Optional[bool] = None
    compartir_workflow: Optional[bool] = None
    metadatos: Optional[Dict[str, Any]] = None

class ServicioTerceroResponse(ServicioTerceroBase):
    id_servicio: UUID
    estado: EstadoServicio
    fecha_solicitud: datetime
    fecha_inicio: Optional[datetime]
    fecha_completado: Optional[datetime]
    facturado: bool
    id_factura: Optional[UUID]
    fecha_creacion: datetime
    fecha_actualizacion: Optional[datetime]
    id_usuario_creador: UUID
    dias_transcurridos: int
    esta_vencido: bool

    class Config:
        from_attributes = True

class ServicioTerceroListResponse(BaseModel):
    items: List[ServicioTerceroResponse]
    total: int
    page: int
    size: int

class ServicioTerceroMetricas(BaseModel):
    total_servicios: int
    por_estado: Dict[str, int]
    por_tipo: Dict[str, int]
    servicios_vencidos: int
    ingresos_pendientes_ui: float
    ingresos_facturados_ui: float
