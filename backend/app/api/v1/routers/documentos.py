import json
from uuid import UUID
from fastapi import APIRouter, Depends, Path, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.core import Expediente
from app.models.operation import Estado, Workflow

from app.api.deps import get_current_active_user
from app.infrastructure.database.session import get_async_session
from app.models.core import Usuario
from app.services.documento_service import DocumentoService
from app.services.notificacion_service import NotificacionService
from app.api.v1.schemas.documento import DocumentoResponse, DocumentoCreate, DocumentoUpdate
from app.api.v1.schemas.common import PaginationParams

router = APIRouter()

@router.post("/expedientes/{id_expediente}/documentos", response_model=DocumentoResponse, tags=["Documentos"])
async def create_documento(
    id_expediente: UUID = Path(..., description="ID del expediente"),
    id_tipo_doc: UUID = Form(...),
    id_tarea: Optional[UUID] = Form(None),
    estado_validacion: str = Form("Pendiente"),
    metadata_documento: str = Form("{}"),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Sube un documento asociado a un expediente."""
    try:
        metadata_dict = json.loads(metadata_documento)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="metadata_documento debe ser un JSON válido")
        
    doc_in = DocumentoCreate(
        id_expediente=id_expediente,
        id_tarea=id_tarea,
        id_tipo_doc=id_tipo_doc,
        estado_validacion=estado_validacion,
        nombre_archivo=file.filename or "unknown",
        metadata_documento=metadata_dict
    )
    documento = await DocumentoService.create_documento(db, id_expediente, doc_in, file, current_user)
    
    # 🔥 Notificación: Documento subido
    notificacion_service = NotificacionService(db)
    
    stmt = select(Expediente).filter(Expediente.id_expediente == id_expediente)
    result = await db.execute(stmt)
    expediente = result.scalar_one_or_none()
    
    if expediente:
        codigo_exp = getattr(expediente, 'codigo_exp', 'Desconocido')
        # Notificar al responsable del expediente
        if expediente.id_responsable and expediente.id_responsable != current_user.id_usuario:
            await notificacion_service.crear_notificacion(
                usuario_id=expediente.id_responsable,
                titulo="📄 Nuevo Documento Subido",
                mensaje=f"Se subió el documento '{file.filename}' en el expediente {codigo_exp}.",
                tipo="INFO",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente",
                accion_url=f"/expedientes/{expediente.id_expediente}"
            )
        
        # Notificar al creador del expediente (si es diferente)
        if expediente.id_creador and expediente.id_creador not in [expediente.id_responsable, current_user.id_usuario]:
            await notificacion_service.crear_notificacion(
                usuario_id=expediente.id_creador,
                titulo="📄 Nuevo Documento Subido",
                mensaje=f"Se subió el documento '{file.filename}' en el expediente {codigo_exp}.",
                tipo="INFO",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente",
                accion_url=f"/expedientes/{expediente.id_expediente}"
            )
            
    return documento

@router.get("/expedientes/{id_expediente}/documentos", tags=["Documentos"])
async def list_documentos_por_expediente(
    id_expediente: UUID = Path(..., description="ID del expediente"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene la lista de documentos asociados a un expediente."""
    documentos, total = await DocumentoService.get_documentos_by_expediente(
        db, 
        id_expediente, 
        skip=pagination.skip, 
        limit=pagination.page_size
    )
    # Cast explicitly to avoid Pydantic issues if we just returned SQLAlchemy objects directly
    items = [DocumentoResponse.model_validate(doc) for doc in documentos]
    return {
        "items": items,
        "total": total,
        "page": pagination.page,
        "limit": pagination.page_size
    }

@router.get("/documentos/{id_documento}", response_model=DocumentoResponse, tags=["Documentos"])
async def get_documento(
    id_documento: UUID = Path(..., description="ID del documento"),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene el detalle de un documento y todas sus versiones."""
    return await DocumentoService.get_documento(db, id_documento)

@router.post("/documentos/{id_documento}/versiones", response_model=DocumentoResponse, tags=["Documentos"])
async def add_version(
    id_documento: UUID = Path(..., description="ID del documento"),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Agrega una nueva versión (archivo) a un documento existente."""
    return await DocumentoService.add_version(db, id_documento, file, current_user)

@router.patch("/documentos/{id_documento}/estado", response_model=DocumentoResponse, tags=["Documentos"])
async def update_estado_documento(
    id_documento: UUID = Path(..., description="ID del documento"),
    estado_validacion: str = Form(...),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Actualiza el estado de validación de un documento (ej: Validado, Observado)."""
    documento = await DocumentoService.update_estado(db, id_documento, estado_validacion, current_user)
    
    # 🔥 Notificación: Documento validado/actualizado
    notificacion_service = NotificacionService(db)
    if documento.id_creador and documento.id_creador != current_user.id_usuario:
        tipo_notif = "SUCCESS" if estado_validacion.lower() in ["aprobado", "validado"] else "WARNING" if estado_validacion.lower() in ["observado", "rechazado"] else "INFO"
        await notificacion_service.crear_notificacion(
            usuario_id=documento.id_creador,
            titulo="📄 Documento Actualizado",
            mensaje=f"Tu documento '{getattr(documento, 'nombre_archivo', 'Desconocido')}' ha sido marcado como {estado_validacion}.",
            tipo=tipo_notif,
            referencia_id=documento.id_documento,
            referencia_tipo="documento",
            accion_url=f"/expedientes/{documento.id_expediente}"
        )
        
    return documento

@router.get("/expedientes/{id_expediente}/validacion", tags=["Documentos"])
async def validar_documentos_expediente(
    id_expediente: UUID = Path(..., description="ID del expediente"),
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """
    Valida si el expediente tiene todos los documentos requeridos
    para su estado actual
    """
    # Obtener expediente con workflow y estado para saber el nombre de ambos
    stmt = select(Expediente).filter(Expediente.id_expediente == id_expediente)
    result = await db.execute(stmt)
    expediente = result.scalar_one_or_none()
    
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
        
    stmt_wf = select(Workflow).filter(Workflow.id_workflow == expediente.id_workflow)
    workflow = (await db.execute(stmt_wf)).scalar_one_or_none()
    
    stmt_est = select(Estado).filter(Estado.id_estado == expediente.id_estado_actual)
    estado = (await db.execute(stmt_est)).scalar_one_or_none()
    
    tipo_tramite = workflow.nombre if workflow else "COMPRAVENTA_DE_INMUEBLE"
    estado_actual = estado.nombre if estado else "Solicitud Inicial"

    return await DocumentoService.validar_documentos_requeridos(
        db,
        id_expediente,
        tipo_tramite,
        estado_actual
    )
