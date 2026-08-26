from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import get_async_session
from app.models.core import Usuario
from app.api.v1.schemas.usuario import UsuarioResponse, UsuarioUpdate
from app.api.v1.schemas.common import PaginationParams, PaginatedResponse
from app.services.usuario_service import UsuarioService
from app.api.deps import get_current_active_user

router = APIRouter()

@router.get("/me", response_model=UsuarioResponse, tags=["Usuarios"])
async def read_users_me(
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtener el perfil del usuario autenticado."""
    return current_user

from app.api.v1.schemas.usuario import PreferenciasNotificacion

@router.patch("/me/preferencias", tags=["Usuarios"])
async def actualizar_preferencias(
    preferencias: PreferenciasNotificacion,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Actualiza las preferencias de notificación del usuario autenticado.
    """
    current_user.preferencias_notificacion = preferencias.model_dump()
    await db.commit()
    await db.refresh(current_user)
    
    return {
        "mensaje": "Preferencias actualizadas exitosamente",
        "preferencias": current_user.preferencias_notificacion
    }

@router.get("/me/preferencias", tags=["Usuarios"])
async def obtener_preferencias(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Obtiene las preferencias de notificación del usuario autenticado.
    """
    return {
        "preferencias": current_user.preferencias_notificacion or {
            "email": True,
            "push": True,
            "eventos": {
                "expediente_creado": True,
                "expediente_cancelado": True,
                "tarea_asignada": True,
                "tarea_completada": True,
                "workflow_avanzado": True,
                "workflow_completado": True,
                "documento_subido": True,
                "documento_validado": True,
                "asignacion_profesional": True
            }
        }
    }

@router.get("", response_model=PaginatedResponse[UsuarioResponse], tags=["Usuarios"])
async def read_usuarios(
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Listar usuarios (idealmente restringido a admins)."""
    # En un sistema real verificaríamos si current_user.rol == 'ADMINISTRADOR'
    if current_user.rol != 'ADMINISTRADOR':
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    usuarios, total = await UsuarioService.get_usuarios(
        db, skip=pagination.skip, limit=pagination.page_size
    )
    
    # PaginatedResponse requires items and pagination object.
    # Note: PaginatedResponse is expected to have items and a pagination obj
    # I'll construct it according to schema
    return {
        "items": usuarios,
        "pagination": {
            "page": pagination.page,
            "page_size": pagination.page_size,
            "total_items": total,
            "total_pages": (total + pagination.page_size - 1) // pagination.page_size
        }
    }

@router.get("/{id_usuario}", response_model=UsuarioResponse, tags=["Usuarios"])
async def read_usuario(
    id_usuario: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtener un usuario por ID."""
    usuario = await UsuarioService.get_usuario(db, id_usuario=id_usuario)
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return usuario

@router.patch("/{id_usuario}", response_model=UsuarioResponse, tags=["Usuarios"])
async def update_usuario(
    id_usuario: UUID,
    user_in: UsuarioUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Actualizar un usuario."""
    # Solo ADMIN o el propio usuario puede actualizar
    if current_user.rol != 'ADMINISTRADOR' and current_user.id_usuario != id_usuario:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    try:
        usuario = await UsuarioService.update_usuario(db, id_usuario, user_in)
        if not usuario:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        return usuario
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
