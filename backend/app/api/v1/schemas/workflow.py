from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID

# ==========================
# Plantilla Tarea
# ==========================
class PlantillaTareaBase(BaseModel):
    titulo: str
    descripcion: str
    tipo_tarea: str = "general"
    prioridad: str = "Media"
    es_automatica: bool = False
    requiere_aprobacion: bool = False

class PlantillaTareaCreate(PlantillaTareaBase):
    id_estado: UUID

class PlantillaTareaResponse(PlantillaTareaBase):
    id_plantilla: UUID
    id_estado: UUID

    model_config = ConfigDict(from_attributes=True)

# ==========================
# Estados
# ==========================
class EstadoBase(BaseModel):
    nombre: str
    sla_esperado_horas: Optional[int] = None

class EstadoCreate(EstadoBase):
    id_workflow: UUID

class EstadoUpdate(BaseModel):
    nombre: Optional[str] = None
    sla_esperado_horas: Optional[int] = None

class EstadoResponse(EstadoBase):
    id_estado: UUID
    id_workflow: UUID
    plantillas_tareas: List[PlantillaTareaResponse] = []
    
    model_config = ConfigDict(from_attributes=True)

# ==========================
# Transiciones
# ==========================
class TransicionBase(BaseModel):
    reglas_avance: Optional[Dict[str, Any]] = None

class TransicionCreate(TransicionBase):
    id_estado_origen: UUID
    id_estado_destino: UUID

class TransicionUpdate(TransicionBase):
    pass

class TransicionResponse(TransicionBase):
    id_transicion: UUID
    id_estado_origen: UUID
    id_estado_destino: UUID

    model_config = ConfigDict(from_attributes=True)

# ==========================
# Workflows
# ==========================
class WorkflowBase(BaseModel):
    nombre: str
    version: Optional[str] = None
    activo: bool = False

class WorkflowCreate(WorkflowBase):
    pass

class WorkflowUpdate(BaseModel):
    nombre: Optional[str] = None
    version: Optional[str] = None
    activo: Optional[bool] = None

class WorkflowDefinitionResponse(WorkflowBase):
    id_workflow: UUID
    
    model_config = ConfigDict(from_attributes=True)

# ==========================
# Ejecución (Execution)
# ==========================
class ValidacionCondicion(BaseModel):
    condicion: str
    cumplida: bool
    detalle: Optional[str] = None

class ValidacionTransicionResponse(BaseModel):
    id_transicion: UUID
    puede_avanzar: bool
    condiciones: List[ValidacionCondicion] = []

class EjecucionReglasResponse(BaseModel):
    transicion_ejecutada: bool
    id_transicion: Optional[UUID] = None
    estado_anterior: Optional[UUID] = None
    estado_nuevo: Optional[UUID] = None
    tareas_creadas: int = 0
    mensaje: str

class AccionDisponibleResponse(BaseModel):
    id_transicion: UUID
    estado_destino: EstadoResponse
    validacion: ValidacionTransicionResponse
