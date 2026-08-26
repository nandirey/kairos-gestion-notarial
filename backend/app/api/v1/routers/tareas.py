from fastapi import APIRouter, Depends, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.infrastructure.database.session import get_async_session as get_db
from app.api.v1.schemas.tarea import TareaResponse, TareaCreate, TareaUpdate, TareaListResponse
from app.services.tarea_service import TareaService
from app.api.v1.schemas.common import PaginationParams

from app.api.deps import get_current_active_user
from app.models.core import Usuario

router = APIRouter()

@router.get("/expedientes/{id_expediente}/tareas", response_model=TareaListResponse, tags=["Tareas"])
async def list_tareas_por_expediente(
    id_expediente: UUID = Path(..., description="ID del expediente"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """Obtiene la lista de tareas asociadas a un expediente específico."""
    tareas, total = await TareaService.get_tareas_by_expediente(
        db, 
        id_expediente, 
        skip=pagination.skip, 
        limit=pagination.page_size
    )
    return {
        "items": tareas,
        "total": total,
        "page": pagination.page,
        "limit": pagination.page_size
    }

@router.post("/expedientes/{id_expediente}/tareas", response_model=TareaResponse, tags=["Tareas"])
async def create_tarea(
    tarea_in: TareaCreate,
    id_expediente: UUID = Path(..., description="ID del expediente"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Crea una nueva tarea asociada a un expediente."""
    return await TareaService.create_tarea(db, id_expediente, tarea_in, current_user)

@router.get("/tareas/me", response_model=List[TareaResponse], tags=["Tareas"])
async def listar_mis_tareas(
    estado: str = Query(None, description="Filtrar por estado"),
    prioridad: str = Query(None, description="Filtrar por prioridad"),
    vencidas: bool = Query(False, description="Mostrar solo vencidas"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Lista todas las tareas asignadas al usuario autenticado."""
    return await TareaService.listar_por_usuario(
        db=db,
        usuario_id=current_user.id_usuario,
        estado=estado,
        prioridad=prioridad,
        vencidas=vencidas,
        limit=limit,
        offset=offset
    )

@router.get("/tareas/me/stats", tags=["Tareas"])
async def obtener_estadisticas_mis_tareas(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene estadísticas de las tareas del usuario."""
    return await TareaService.obtener_estadisticas_usuario(db, current_user.id_usuario)

@router.get("/tareas/{id_tarea}", response_model=TareaResponse, tags=["Tareas"])
async def get_tarea(
    id_tarea: UUID = Path(..., description="ID de la tarea"),
    db: AsyncSession = Depends(get_db)
):
    """Obtiene los detalles de una tarea específica."""
    return await TareaService.get_tarea(db, id_tarea)

@router.patch("/tareas/{id_tarea}", response_model=TareaResponse, tags=["Tareas"])
async def update_tarea(
    tarea_in: TareaUpdate,
    id_tarea: UUID = Path(..., description="ID de la tarea"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Actualiza una tarea. Si se marca como completada o en progreso, actualiza las fechas correspondientes."""
    return await TareaService.update_tarea(db, id_tarea, tarea_in, current_user)
