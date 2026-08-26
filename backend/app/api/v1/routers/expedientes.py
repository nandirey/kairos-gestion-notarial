from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.api.v1.schemas.expediente import ExpedienteCreate, ExpedienteResponse, ExpedienteListItem, TransicionExpedienteCreate, AsignacionRequest, CargaProfesionalResponse
from app.api.v1.schemas.common import PaginatedResponse
from app.application.use_cases.expedientes.crear_expediente import crear_expediente_use_case
from app.application.use_cases.expedientes.obtener_expediente import obtener_expediente_use_case
from app.application.use_cases.expedientes.listar_expedientes import listar_expedientes_use_case
from app.application.use_cases.expedientes.transicionar_expediente import transicionar_expediente_use_case
from app.services.asignacion_service import AsignacionService, ValidationError
from app.services.expediente_workflow_service import ExpedienteWorkflowService

from app.api.deps import get_current_active_user
from app.models.core import Usuario

router = APIRouter()

@router.post("/{id_expediente}/transicion", response_model=ExpedienteResponse)
async def transicionar_expediente(
    id_expediente: UUID,
    data: TransicionExpedienteCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    return await transicionar_expediente_use_case(id_expediente, data, session, current_user)

@router.post("/", response_model=ExpedienteResponse, status_code=status.HTTP_201_CREATED)
async def crear_expediente(
    data: ExpedienteCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
) -> Any:
    return await crear_expediente_use_case(data, session, current_user)

@router.get("/{id_expediente}", response_model=ExpedienteResponse)
async def obtener_expediente(
    id_expediente: UUID,
    session: AsyncSession = Depends(get_async_session)
) -> Any:
    return await obtener_expediente_use_case(id_expediente, session)

@router.get("/", response_model=PaginatedResponse[ExpedienteListItem])
async def listar_expedientes(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(20, ge=1, le=100, description="Tamaño de la página"),
    incluir_cancelados: bool = Query(False, description="Incluir expedientes cancelados/inactivos"),
    session: AsyncSession = Depends(get_async_session)
) -> Any:
    return await listar_expedientes_use_case(page, page_size, incluir_cancelados, session)

@router.patch("/{id_expediente}/asignar", response_model=Dict[str, Any])
async def asignar_responsable(
    id_expediente: UUID,
    payload: AsignacionRequest,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    service = AsignacionService(session)
    responsable_id = payload.responsable_id
    notas = payload.notas
    
    # Si no se especifica responsable, auto-asignación
    if not responsable_id:
        if not current_user.rol or current_user.rol.lower() not in ["notario", "administrador"]:
            raise HTTPException(status_code=403, detail="Solo notarios pueden auto-asignarse")
        responsable_id = current_user.id_usuario
    
    # Asignación manual
    if not current_user.rol or current_user.rol.lower() not in ["administrador", "gerente", "notario"]:
        raise HTTPException(status_code=403, detail="No autorizado para asignar profesionales")
    
    try:
        return await service.asignar_responsable(
            id_expediente, responsable_id, current_user.id_usuario, notas
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/asignacion/pendientes", response_model=Dict[str, Any])
async def listar_pendientes_asignacion(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    prioridad: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    service = AsignacionService(session)
    return await service.obtener_pendientes(limit, offset, prioridad)

@router.get("/asignacion/carga", response_model=List[CargaProfesionalResponse])
async def ver_carga_profesionales(
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    if not current_user.rol or current_user.rol.lower() not in ["administrador", "gerente"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = AsignacionService(session)
    return await service.obtener_carga_profesionales()

@router.post("/{id_expediente}/completar-paso")
async def completar_paso_expediente(
    id_expediente: UUID,
    request: Dict[str, Any],
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Completa el paso actual del workflow asociado al expediente
    """
    service = ExpedienteWorkflowService(session)
    
    try:
        result = await service.completar_paso_actual(
            expediente_id=id_expediente,
            usuario_id=current_user.id_usuario,
            variables=request.get("variables", {})
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{id_expediente}/workflow-status")
async def obtener_estado_workflow_expediente(
    id_expediente: UUID,
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Obtiene el estado del workflow para un expediente
    """
    service = ExpedienteWorkflowService(session)
    
    try:
        status = await service.obtener_estado_expediente(id_expediente)
        return status
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{id_expediente}/cancelar")
async def cancelar_expediente(
    id_expediente: UUID,
    payload: Dict[str, str],
    session: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Cancela un expediente de forma lógica.
    Requiere motivo de cancelación (mínimo 5 caracteres).
    """
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE", "NOTARIO"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    motivo = payload.get("motivo")
    if not motivo or len(motivo.strip()) < 5:
        raise HTTPException(
            status_code=400,
            detail="Debe proporcionar un motivo de cancelación (mínimo 5 caracteres)"
        )
    
    from app.application.use_cases.expedientes.cancelar_expediente import CancelarExpedienteUseCase
    use_case = CancelarExpedienteUseCase(session)
    
    try:
        expediente = await use_case.execute(
            id_expediente,
            current_user.id_usuario,
            motivo.strip()
        )
        return {
            "id_expediente": expediente.id_expediente,
            "estado": expediente.estado,
            "mensaje": "Expediente cancelado exitosamente"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
