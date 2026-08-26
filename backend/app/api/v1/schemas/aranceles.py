from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime

class ArancelBase(BaseModel):
    tipo_tramite: str = Field(..., max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    monto_base_ui: float = Field(..., gt=0)
    monto_minimo_ui: Optional[float] = Field(None, gt=0)
    monto_maximo_ui: Optional[float] = Field(None, gt=0)
    tipo_calculo: str = "fijo"
    porcentaje_aplicado: Optional[float] = Field(None, ge=0, le=100)
    valor_referencia: Optional[str] = None
    iva_aplica: bool = True
    iva_porcentaje: float = 22.0
    impuestos_adicionales: Optional[Dict[str, Any]] = None

    @field_validator('monto_maximo_ui')
    @classmethod
    def validate_maximo(cls, v, info):
        if v and info.data.get('monto_minimo_ui') and v < info.data['monto_minimo_ui']:
            raise ValueError('El monto máximo debe ser mayor que el mínimo')
        return v

class ArancelCreate(ArancelBase):
    pass

class ArancelUpdate(BaseModel):
    tipo_tramite: Optional[str] = Field(None, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    monto_base_ui: Optional[float] = Field(None, gt=0)
    monto_minimo_ui: Optional[float] = Field(None, gt=0)
    monto_maximo_ui: Optional[float] = Field(None, gt=0)
    tipo_calculo: Optional[str] = None
    porcentaje_aplicado: Optional[float] = Field(None, ge=0, le=100)
    valor_referencia: Optional[str] = None
    iva_aplica: Optional[bool] = None
    iva_porcentaje: Optional[float] = None
    impuestos_adicionales: Optional[Dict[str, Any]] = None
    activo: Optional[bool] = None

class ArancelResponse(ArancelBase):
    id_arancel: UUID
    version: int
    fecha_creacion: datetime
    fecha_actualizacion: Optional[datetime]
    id_usuario_creador: UUID
    id_usuario_actualizador: Optional[UUID]
    activo: bool
    historial_cambios: Optional[List[Dict[str, Any]]] = None
    
    class Config:
        from_attributes = True
