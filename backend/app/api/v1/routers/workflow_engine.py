from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.api.deps import get_async_session, get_current_active_user
from app.models.core import Usuario
from app.core.workflow_engine import WorkflowEngine
from app.core.workflow_context import WorkflowActor
from app.schemas.workflow_engine import (
    StartWorkflowRequest,
    CompleteStepRequest,
    WorkflowInstanceResponse
)

router = APIRouter()

@router.post("/instances", response_model=WorkflowInstanceResponse)
async def start_workflow(
    request: StartWorkflowRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    engine = WorkflowEngine(db)
    try:
        instance = await engine.start(
            compiled_workflow_id=request.compiled_workflow_id,
            expediente_id=request.expediente_id,
            initial_variables=request.initial_variables
        )
        return WorkflowInstanceResponse(
            id=instance.id_workflow_instance,
            status=instance.status,
            current_step_id=instance.current_step_id,
            variables=instance.variables,
            started_at=instance.started_at.isoformat() if instance.started_at else "",
            completed_at=instance.completed_at.isoformat() if instance.completed_at else None
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/instances/{instance_id}/complete")
async def complete_step(
    instance_id: UUID,
    request: CompleteStepRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    actor = WorkflowActor(
        user_id=current_user.id_usuario,
        role=current_user.rol,
        name=f"{current_user.nombre} {current_user.apellido}" if hasattr(current_user, 'nombre') else None
    )
    
    engine = WorkflowEngine(db)
    try:
        result = await engine.complete_step(
            instance_id=instance_id,
            variables=request.variables,
            actor=actor
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/instances/{instance_id}/status")
async def get_workflow_status(
    instance_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    engine = WorkflowEngine(db)
    try:
        status = await engine.get_status(instance_id)
        return status
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
