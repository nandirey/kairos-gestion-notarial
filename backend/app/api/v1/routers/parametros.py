from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

from app.infrastructure.database.session import get_async_session
from app.api.deps import get_current_active_user
from app.models.core import Usuario
from app.services.parametros_service import ParametrosService
from app.services.auditoria_service import AuditoriaService

router = APIRouter(prefix="/parametros", tags=["Parámetros"])

class ParametroUpdate(BaseModel):
    valor: str
    tipo_dato: str = "string"
    descripcion: Optional[str] = None

class ParametroResponse(BaseModel):
    clave: str
    valor: str
    tipo_dato: str
    descripcion: Optional[str] = None
    fecha_actualizacion: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

@router.get("/all", response_model=List[ParametroResponse])
async def listar_parametros(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ParametrosService(db)
    parametros = await service.listar()
    return parametros

@router.get("/{clave}", response_model=ParametroResponse)
async def obtener_parametro(
    clave: str,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ParametrosService(db)
    parametro = await service.obtener(clave)
    if not parametro:
        raise HTTPException(status_code=404, detail="Parámetro no encontrado")
    return parametro

@router.put("/{clave}", response_model=ParametroResponse)
async def actualizar_parametro(
    clave: str,
    data: ParametroUpdate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = ParametrosService(db)
    parametro = await service.actualizar(clave, data.valor, current_user.id_usuario, data.tipo_dato)
    
    auditoria = AuditoriaService(db)
    await auditoria.registrar(
        usuario_id=current_user.id_usuario,
        accion="ACTUALIZAR_PARAMETRO",
        modulo="parametros",
        detalles={"clave": clave, "valor": data.valor}
    )
    
    return parametro
