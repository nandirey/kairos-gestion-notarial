from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from uuid import UUID
import jwt
from jwt.exceptions import InvalidTokenError

from app.infrastructure.database.session import get_async_session
from app.api.deps import get_current_active_user, get_current_user
from app.core.websocket_manager import manager
from app.models.core import Usuario
from app.services.notificacion_service import NotificacionService
from app.services.usuario_service import UsuarioService
from app.core.security import SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/notificaciones", tags=["Notificaciones"])

@router.get("/")
async def listar_notificaciones(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    solo_no_leidas: bool = Query(False),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Lista las notificaciones del usuario autenticado."""
    service = NotificacionService(db)
    return await service.listar(current_user.id_usuario, limit, offset, solo_no_leidas)

@router.put("/{notificacion_id}/leer")
async def marcar_leida(
    notificacion_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Marca una notificación como leída."""
    service = NotificacionService(db)
    result = await service.marcar_leida(notificacion_id, current_user.id_usuario)
    if not result:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    return {"success": True}

@router.put("/accion/leer-todas")
async def marcar_todas_leidas(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Marca todas las notificaciones como leídas."""
    service = NotificacionService(db)
    count = await service.marcar_todas_leidas(current_user.id_usuario)
    return {"success": True, "marcadas": count}

@router.get("/contador")
async def contar_no_leidas(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene el número de notificaciones no leídas."""
    service = NotificacionService(db)
    count = await service.contar_no_leidas(current_user.id_usuario)
    return {"no_leidas": count}

async def get_user_from_token_ws(token: str, db: AsyncSession) -> Optional[Usuario]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            return None
        import uuid
        user_id_uuid = uuid.UUID(user_id_str)
        user = await UsuarioService.get_usuario(db, id_usuario=user_id_uuid)
        return user
    except (InvalidTokenError, ValueError):
        return None

@router.websocket("/ws")
async def websocket_notificaciones(
    websocket: WebSocket,
    token: str = Query(...),
    db: AsyncSession = Depends(get_async_session)
):
    """
    WebSocket para notificaciones en tiempo real.
    Autenticación mediante token JWT en query string.
    """
    usuario = await get_user_from_token_ws(token, db)
    if not usuario or not usuario.activo:
        await websocket.close(code=1008)
        return
        
    try:
        # Conectar
        await manager.connect(str(usuario.id_usuario), websocket)
        
        # Enviar estado inicial
        await websocket.send_json({"type": "connected", "status": "ok"})
        
        # Mantener conexión abierta
        while True:
            # Esperar mensajes (por ahora solo mantenemos la conexión viva)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
            
    except WebSocketDisconnect:
        manager.disconnect(str(usuario.id_usuario), websocket)
    except Exception as e:
        print(f"Error en WebSocket: {e}")
        try:
            manager.disconnect(str(usuario.id_usuario), websocket)
            await websocket.close(code=1011)
        except:
            pass
