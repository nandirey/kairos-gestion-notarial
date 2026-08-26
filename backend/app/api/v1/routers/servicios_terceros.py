from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Optional
from uuid import UUID

from app.api.deps import get_current_active_user
from app.infrastructure.database.session import get_async_session
from app.models.core import Usuario
from app.models.servicio_tercero import EstadoServicio
from app.api.v1.schemas.servicio_tercero import (
    ServicioTerceroCreate,
    ServicioTerceroUpdate,
    ServicioTerceroResponse,
    ServicioTerceroListResponse,
    ServicioTerceroMetricas
)
from app.services.servicio_tercero_service import ServicioTerceroService

router = APIRouter()

@router.get("/", response_model=ServicioTerceroListResponse)
async def listar_servicios(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    cliente_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    service = ServicioTerceroService(db)
    return await service.listar(skip=skip, limit=limit, cliente_id=cliente_id)

@router.get("/metricas", response_model=ServicioTerceroMetricas)
async def obtener_metricas(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    service = ServicioTerceroService(db)
    return await service.obtener_metricas()

@router.post("/", response_model=ServicioTerceroResponse)
async def crear_servicio(
    *,
    db: AsyncSession = Depends(get_async_session),
    servicio_in: ServicioTerceroCreate,
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    if current_user.rol.lower() not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado para crear servicios")
        
    service = ServicioTerceroService(db)
    return await service.crear(servicio_in, current_user.id_usuario)

@router.get("/{servicio_id}", response_model=ServicioTerceroResponse)
async def obtener_servicio(
    servicio_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    service = ServicioTerceroService(db)
    servicio = await service.obtener_por_id(servicio_id)
    if not servicio:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    return servicio

@router.patch("/{servicio_id}", response_model=ServicioTerceroResponse)
async def actualizar_servicio(
    servicio_id: UUID,
    servicio_in: ServicioTerceroUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    if current_user.rol.lower() not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado para modificar servicios")
        
    service = ServicioTerceroService(db)
    try:
        return await service.actualizar(servicio_id, servicio_in)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{servicio_id}/estado", response_model=ServicioTerceroResponse)
async def actualizar_estado_servicio(
    servicio_id: UUID,
    estado: EstadoServicio,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    service = ServicioTerceroService(db)
    try:
        return await service.actualizar_estado(servicio_id, estado, current_user.id_usuario)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
