from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uuid

from app.infrastructure.database.session import get_async_session
from app.api.deps import get_current_active_user
from app.api.v1.schemas.cliente import ClienteResponse, ClienteCreate, ClienteUpdate
from app.services.cliente_service import ClienteService
from app.models.core import Usuario

router = APIRouter()

@router.get("/", response_model=List[ClienteResponse])
async def list_clientes(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    activos_solo: bool = True,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    return await ClienteService.get_all(db, skip, limit, search, activos_solo)

@router.post("/", response_model=ClienteResponse, status_code=201)
async def create_cliente(
    cliente_in: ClienteCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    return await ClienteService.create(db, cliente_in, current_user.id_usuario)

@router.get("/{cliente_id}", response_model=ClienteResponse)
async def get_cliente(
    cliente_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    return await ClienteService.get_by_id(db, cliente_id)

@router.patch("/{cliente_id}", response_model=ClienteResponse)
async def update_cliente(
    cliente_id: uuid.UUID,
    cliente_in: ClienteUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    return await ClienteService.update(db, cliente_id, cliente_in)

@router.delete("/{cliente_id}")
async def delete_cliente(
    cliente_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    return await ClienteService.delete(db, cliente_id)
