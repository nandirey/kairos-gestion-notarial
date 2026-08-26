from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import date

class ReporteFilter(BaseModel):
    fecha_inicio: date
    fecha_fin: date
    tipo_tramite: Optional[str] = None
    profesional_id: Optional[str] = None
    estado: Optional[str] = None

# ============================================
# Reporte de Productividad
# ============================================

class ProductividadPorUsuario(BaseModel):
    usuario_id: str
    nombre: str
    rol: str
    expedientes_creados: int
    expedientes_completados: int
    tareas_completadas: int
    tiempo_promedio_dias: Optional[float] = None

class ProductividadResponse(BaseModel):
    periodo: str
    total_expedientes: int
    total_tareas: int
    por_usuario: List[ProductividadPorUsuario]
    por_estado: Dict[str, int]

# ============================================
# Reporte de Tiempos de Workflow
# ============================================

class TiempoPromedioPorPaso(BaseModel):
    paso_nombre: str
    promedio_dias: float
    minimo_dias: float
    maximo_dias: float
    cantidad_instancias: int

class TiemposWorkflowResponse(BaseModel):
    periodo: str
    promedio_total_dias: float
    por_tipo_tramite: Dict[str, float]
    por_paso: List[TiempoPromedioPorPaso]

# ============================================
# Reporte Financiero
# ============================================

class ResumenFinanciero(BaseModel):
    total_facturado: float
    total_cobrado: float
    total_pendiente: float
    total_anulado: float
    cantidad_facturas: int
    cantidad_pagadas: int
    cantidad_vencidas: int

class FinancieroPorTipo(BaseModel):
    tipo_tramite: str
    cantidad: int
    total_facturado: float
    promedio_por_expediente: float

class FinancieroPorPeriodo(BaseModel):
    periodo: str
    total_facturado: float
    cantidad_expedientes: int

class ReporteFinancieroResponse(BaseModel):
    resumen: ResumenFinanciero
    por_tipo_tramite: List[FinancieroPorTipo]
    tendencia_mensual: List[FinancieroPorPeriodo]
