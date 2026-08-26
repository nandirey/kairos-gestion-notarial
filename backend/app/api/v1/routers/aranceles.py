from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from app.api.deps import get_current_active_user
from app.infrastructure.database.session import get_async_session
from app.models.core import Usuario
from app.services.aranceles_service import ArancelesService
from app.api.v1.schemas.aranceles import ArancelCreate, ArancelUpdate, ArancelResponse

router = APIRouter()

@router.get("/tipos-tramite", response_model=List[str])
async def obtener_tipos_tramite(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Obtiene la lista de tipos de trámite únicos y activos.
    Usa SELECT DISTINCT para optimizar la consulta.
    """
    service = ArancelesService(db)
    return await service.obtener_tipos_tramite_activos()

@router.get("/", response_model=List[ArancelResponse])
async def listar_aranceles(
    activo: Optional[bool] = Query(None),
    tipo_calculo: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Lista todos los aranceles"""
    service = ArancelesService(db)
    return await service.listar(activo, tipo_calculo)

@router.get("/{arancel_id}", response_model=ArancelResponse)
async def obtener_arancel(
    arancel_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene un arancel por ID"""
    service = ArancelesService(db)
    arancel = await service.obtener(arancel_id)
    if not arancel:
        raise HTTPException(status_code=404, detail="Arancel no encontrado")
    return arancel

@router.post("/", response_model=ArancelResponse, status_code=201)
async def crear_arancel(
    data: ArancelCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Crea un nuevo arancel (solo administradores)"""
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ArancelesService(db)
    return await service.crear(data, current_user.id_usuario)

@router.put("/{arancel_id}", response_model=ArancelResponse)
async def actualizar_arancel(
    arancel_id: UUID,
    data: ArancelUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Actualiza un arancel (solo administradores)"""
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ArancelesService(db)
    arancel = await service.actualizar(arancel_id, data, current_user.id_usuario)
    if not arancel:
        raise HTTPException(status_code=404, detail="Arancel no encontrado")
    return arancel

@router.delete("/{arancel_id}", status_code=204)
async def eliminar_arancel(
    arancel_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Desactiva un arancel (soft delete, solo administradores)"""
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ArancelesService(db)
    result = await service.desactivar(arancel_id, current_user.id_usuario)
    if not result:
        raise HTTPException(status_code=404, detail="Arancel no encontrado")
