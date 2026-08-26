from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.api.v1.schemas.protocolo import ProtocoloCreate, ProtocoloUpdate, ProtocoloResponse
from app.services.protocolo_service import ProtocoloService
from app.api.deps import get_current_active_user
from app.models.core import Usuario

router = APIRouter()

@router.post("/", response_model=ProtocoloResponse, status_code=status.HTTP_201_CREATED)
async def crear_protocolo(
    data: ProtocoloCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Crea la versión 1 de un protocolo para un arancel"""
    if not current_user.rol or current_user.rol.lower() not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    service = ProtocoloService(session)
    try:
        return await service.crear(data, current_user.id_usuario)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{id_protocolo}", response_model=ProtocoloResponse)
async def actualizar_protocolo(
    id_protocolo: UUID,
    data: ProtocoloUpdate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Actualiza un protocolo creando una nueva versión inmutable"""
    if not current_user.rol or current_user.rol.lower() not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
        
    service = ProtocoloService(session)
    try:
        return await service.actualizar(id_protocolo, data, current_user.id_usuario)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/tramite/{tipo_tramite}", response_model=ProtocoloResponse)
async def obtener_protocolo_activo(
    tipo_tramite: str,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Obtiene el protocolo activo para un tipo de trámite"""
    service = ProtocoloService(session)
    protocolo = await service.obtener_activo_por_tipo_tramite(tipo_tramite)
    
    if not protocolo:
        raise HTTPException(status_code=404, detail="Protocolo no encontrado para este trámite")
    return protocolo

@router.get("/arancel/{id_arancel}/versiones", response_model=List[ProtocoloResponse])
async def listar_versiones_protocolo(
    id_arancel: UUID,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    """Lista todas las versiones del protocolo de un arancel"""
    service = ProtocoloService(session)
    return await service.listar_versiones(id_arancel)
