from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

class CatalogoArancelBase(BaseModel):
    tipo_tramite: str
    descripcion: Optional[str] = None
    monto_base_ui: float
    monto_minimo_ui: Optional[float] = None
    monto_maximo_ui: Optional[float] = None
    porcentaje_honorarios: Optional[float] = None
    porcentaje_sobre_ui: Optional[float] = None
    impuestos_aplicables: Optional[Dict[str, Any]] = None
    regulado: Optional[bool] = True
    activo: Optional[bool] = True

class CatalogoArancelCreate(CatalogoArancelBase):
    pass

class CatalogoArancelUpdate(BaseModel):
    descripcion: Optional[str] = None
    monto_base_ui: Optional[float] = None
    monto_minimo_ui: Optional[float] = None
    monto_maximo_ui: Optional[float] = None
    porcentaje_honorarios: Optional[float] = None
    porcentaje_sobre_ui: Optional[float] = None
    impuestos_aplicables: Optional[Dict[str, Any]] = None
    regulado: Optional[bool] = None
    activo: Optional[bool] = None

class CatalogoArancelResponse(CatalogoArancelBase):
    id_arancel: UUID
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    id_usuario_creador: Optional[UUID] = None

    class Config:
        from_attributes = True

class FacturaCreate(BaseModel):
    id_expediente: UUID
    valor_inmueble: Optional[float] = None
    ajuste_manual_ui: Optional[float] = None
    razon_ajuste: Optional[str] = None

class FacturaResponse(BaseModel):
    id_factura: UUID
    id_expediente: UUID
    id_cliente: UUID
    numero_factura: str
    numero_cfe: Optional[str] = None
    cliente_nombre: str
    estado: str
    fecha_emision: datetime
    subtotal_ui: float
    iva_ui: float
    total_ui: float
    subtotal_pesos: float
    iva_pesos: float
    total_pesos: float
    valor_ui: float

    class Config:
        from_attributes = True

class FacturaDetalleItemResponse(BaseModel):
    concepto: str
    cantidad: int
    precio_unitario_ui: float
    precio_unitario_pesos: float
    subtotal_ui: float
    subtotal_pesos: float

class HistorialCFEResponse(BaseModel):
    fecha: datetime
    estado: str
    codigo: Optional[str] = None
    mensaje: Optional[str] = None

class FacturaDetalleResponse(FacturaResponse):
    fecha_vencimiento: Optional[datetime] = None
    cliente_documento: Optional[str] = None
    cliente_direccion: Optional[str] = None
    emisor_nombre: Optional[str] = None
    emisor_ruc: Optional[str] = None
    emisor_direccion: Optional[str] = None
    detalles: List[FacturaDetalleItemResponse] = []
    historial_cfe: List[HistorialCFEResponse] = []


class PagoCreate(BaseModel):
    monto_pesos: float
    monto_ui: float
    metodo_pago: str
    referencia: Optional[str] = None
    notas: Optional[str] = None
