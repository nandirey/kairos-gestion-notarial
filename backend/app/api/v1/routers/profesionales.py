from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.api.deps import get_current_active_user
from app.models.core import Usuario
from app.services.profesional_service import ProfesionalService, ValidationError, NotFoundError
from app.api.v1.schemas.profesional import (
    ProfesionalCreate,
    ProfesionalUpdate,
    ProfesionalResponse,
    ProfesionalListResponse,
    CargaTrabajoResponse
)

router = APIRouter()

@router.get("/", response_model=ProfesionalListResponse)
async def listar_profesionales(
    estado: Optional[str] = Query(None, description="activo, inactivo, vacaciones, licencia"),
    especialidad: Optional[str] = Query(None, description="civil, comercial, familia, etc."),
    search: Optional[str] = Query(None, description="Buscar por nombre, matrícula, RUC"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Lista profesionales con filtros"""
    service = ProfesionalService(session)
    return await service.listar(estado, especialidad, search, limit, offset)

@router.get("/disponibles", response_model=List[ProfesionalResponse])
async def obtener_profesionales_disponibles(
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Obtiene profesionales disponibles para asignación"""
    service = ProfesionalService(session)
    return await service.obtener_disponibles(limit)

@router.get("/{profesional_id}", response_model=ProfesionalResponse)
async def obtener_profesional(
    profesional_id: UUID,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Obtiene un profesional por ID"""
    service = ProfesionalService(session)
    profesional = await service._obtener(profesional_id)
    if not profesional:
        raise HTTPException(status_code=404, detail="Profesional no encontrado")
    return profesional

@router.get("/{profesional_id}/carga", response_model=CargaTrabajoResponse)
async def obtener_carga_trabajo(
    profesional_id: UUID,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Obtiene la carga de trabajo de un profesional"""
    service = ProfesionalService(session)
    try:
        return await service.obtener_carga_trabajo(profesional_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/", response_model=ProfesionalResponse, status_code=status.HTTP_201_CREATED)
async def crear_profesional(
    data: ProfesionalCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Crea un nuevo profesional"""
    rol = current_user.rol.lower() if current_user.rol else ""
    if rol not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ProfesionalService(session)
    try:
        data_dict = data.model_dump(exclude={"id_usuario"})
        return await service.crear(
            data.id_usuario,
            data_dict,
            current_user.id_usuario
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{profesional_id}", response_model=ProfesionalResponse)
async def actualizar_profesional(
    profesional_id: UUID,
    data: ProfesionalUpdate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Actualiza un profesional"""
    rol = current_user.rol.lower() if current_user.rol else ""
    if rol not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ProfesionalService(session)
    try:
        data_dict = data.model_dump(exclude_unset=True)
        return await service.actualizar(
            profesional_id,
            data_dict,
            current_user.id_usuario
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{profesional_id}", status_code=status.HTTP_204_NO_CONTENT)
async def desactivar_profesional(
    profesional_id: UUID,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Desactiva un profesional"""
    rol = current_user.rol.lower() if current_user.rol else ""
    if rol not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ProfesionalService(session)
    try:
        await service.desactivar(profesional_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
