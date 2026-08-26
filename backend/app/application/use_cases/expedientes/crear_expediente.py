from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.api.v1.schemas.expediente import ExpedienteCreate, ExpedienteResponse
from app.infrastructure.repositories.expediente_repository import ExpedienteRepository
from app.models.core import Expediente, ParteExpediente, Usuario
from app.models.governance import Auditoria
from app.models.operation import Evento
from app.domain.workflow.value_objects.workflow_context import WorkflowActor
from app.services.expediente_workflow_service import ExpedienteWorkflowService
from app.services.notificacion_service import NotificacionService

async def crear_expediente_use_case(data: ExpedienteCreate, session: AsyncSession, current_user: Usuario) -> ExpedienteResponse:
    exp_repo = ExpedienteRepository(session)

    # No validation yet since we will start the workflow after creating the entity

    # 3. Crear Entidad Expediente
    expediente_in = {
        "codigo_exp": data.codigo_exp,
        "tipo_tramite": data.tipo_tramite,
        "id_protocolo": None,
        "version_protocolo": None,
        "paso_actual_orden": 1,
        "estado_actual": "INICIO",
        "id_creador": current_user.id_usuario,
        "id_cliente": data.id_cliente,
        "datos_especificos": data.datos_especificos or {}
    }
    
    expediente = await exp_repo.create(expediente_in)

    # Añadir partes si las hay
    for parte_data in data.partes:
        parte = ParteExpediente(
            id_expediente=expediente.id_expediente,
            id_persona=parte_data.id_persona,
            rol_en_expediente=parte_data.rol_en_expediente
        )
        session.add(parte)
    await session.flush()
    # Refresh to load partes
    await session.refresh(expediente, ["partes"])

    # 4. Crear Evento
    evento = Evento(
        tipo_evento="EXPEDIENTE_CREADO",
        id_expediente=expediente.id_expediente,
        id_actor=current_user.id_usuario,
        payload={"codigo_exp": expediente.codigo_exp, "tipo_tramite": data.tipo_tramite}
    )
    await exp_repo.create_evento(evento)
    
    # 5. Inicializar Workflow
    workflow_service = ExpedienteWorkflowService(session)
    try:
        workflow_instance = await workflow_service.iniciar_workflow_para_expediente(
            expediente_id=expediente.id_expediente,
            tipo_tramite=data.tipo_tramite,
            usuario_id=current_user.id_usuario,
            variables_iniciales=data.datos_especificos or {}
        )
    except Exception as e:
        print(f"Failed to start workflow instance: {e}")
        # Revert the creation if workflow fails so we don't have broken expedientes
        await session.rollback()
        raise HTTPException(status_code=400, detail=f"No se pudo iniciar el workflow: {str(e)}")

    # 6. Crear Auditoría
    auditoria = Auditoria(
        accion="CREAR_EXPEDIENTE",
        id_usuario=current_user.id_usuario,
        contexto={
            "entidad": "Expediente",
            "id_entidad": str(expediente.id_expediente),
            "estado_inicial": expediente.estado_actual
        }
    )
    await exp_repo.create_auditoria(auditoria)

    # 7. Notificaciones
    notificacion_service = NotificacionService(session)
    
    # Notificar al creador
    await notificacion_service.crear_notificacion(
        usuario_id=current_user.id_usuario,
        titulo="📋 Expediente Creado",
        mensaje=f"El expediente {expediente.codigo_exp} fue creado exitosamente.",
        tipo="SUCCESS",
        referencia_id=expediente.id_expediente,
        referencia_tipo="expediente",
        accion_url=f"/expedientes/{expediente.id_expediente}"
    )
    
    # Notificar al responsable (si es diferente al creador)
    # Nota: Durante la creación inicial, el responsable_id no existe, pero en un futuro podría.
    if hasattr(expediente, 'id_responsable') and expediente.id_responsable and expediente.id_responsable != current_user.id_usuario:
        await notificacion_service.crear_notificacion(
            usuario_id=expediente.id_responsable,
            titulo="📋 Nuevo Expediente Asignado",
            mensaje=f"El expediente {expediente.codigo_exp} te ha sido asignado.",
            tipo="INFO",
            referencia_id=expediente.id_expediente,
            referencia_tipo="expediente",
            accion_url=f"/expedientes/{expediente.id_expediente}"
        )

    # 8. Emitir Analytics Event (DomainEvent)
    from app.analytics.infrastructure.event_store import EventStore
    EventStore.record_event(
        db=session,
        event_type="ExpedienteCreated",
        aggregate_type="expediente",
        aggregate_id=expediente.id_expediente,
        user_id=current_user.id_usuario,
        payload={
            "tipo_tramite": data.tipo_tramite,
            "codigo_exp": expediente.codigo_exp
        }
    )

    # 9. Confirmar transacción
    await session.commit()
    
    # 9. Invalidar caché del dashboard
    from app.services.cache_service import get_cache_service
    cache = get_cache_service()
    await cache.delete_pattern("dashboard:summary:*")

    # Retornar Pydantic Schema
    return ExpedienteResponse.model_validate(expediente)
