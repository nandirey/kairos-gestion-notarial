from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.operation import Workflow, Estado, Transicion, PlantillaTarea
from app.api.v1.schemas.workflow import (
    WorkflowCreate, WorkflowUpdate,
    EstadoCreate, EstadoUpdate,
    TransicionCreate, TransicionUpdate,
    PlantillaTareaCreate
)

class WorkflowAdminService:
    @staticmethod
    async def get_workflow(db: AsyncSession, id_workflow: UUID) -> Workflow:
        stmt = select(Workflow).filter(Workflow.id_workflow == id_workflow)
        result = await db.execute(stmt)
        workflow = result.scalar_one_or_none()
        if not workflow:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow no encontrado")
        return workflow

    @staticmethod
    async def create_workflow(db: AsyncSession, data: WorkflowCreate) -> Workflow:
        workflow = Workflow(**data.model_dump())
        db.add(workflow)
        await db.commit()
        await db.refresh(workflow)
        return workflow

    @staticmethod
    async def update_workflow(db: AsyncSession, id_workflow: UUID, data: WorkflowUpdate) -> Workflow:
        workflow = await WorkflowAdminService.get_workflow(db, id_workflow)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(workflow, key, value)
        await db.commit()
        await db.refresh(workflow)
        return workflow

    @staticmethod
    async def activar_workflow(db: AsyncSession, id_workflow: UUID) -> Workflow:
        workflow = await WorkflowAdminService.get_workflow(db, id_workflow)
        workflow.activo = True
        await db.commit()
        await db.refresh(workflow)
        return workflow

    # =================
    # Estados
    # =================
    @staticmethod
    async def get_estado(db: AsyncSession, id_estado: UUID) -> Estado:
        stmt = select(Estado).options(selectinload(Estado.plantillas_tareas)).filter(Estado.id_estado == id_estado)
        result = await db.execute(stmt)
        estado = result.scalar_one_or_none()
        if not estado:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estado no encontrado")
        return estado

    @staticmethod
    async def create_estado(db: AsyncSession, data: EstadoCreate) -> Estado:
        await WorkflowAdminService.get_workflow(db, data.id_workflow)
        estado = Estado(**data.model_dump())
        db.add(estado)
        await db.commit()
        await db.refresh(estado)
        return estado

    @staticmethod
    async def update_estado(db: AsyncSession, id_estado: UUID, data: EstadoUpdate) -> Estado:
        estado = await WorkflowAdminService.get_estado(db, id_estado)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(estado, key, value)
        await db.commit()
        await db.refresh(estado)
        return estado

    # =================
    # Transiciones
    # =================
    @staticmethod
    async def create_transicion(db: AsyncSession, data: TransicionCreate) -> Transicion:
        await WorkflowAdminService.get_estado(db, data.id_estado_origen)
        await WorkflowAdminService.get_estado(db, data.id_estado_destino)
        transicion = Transicion(**data.model_dump())
        db.add(transicion)
        await db.commit()
        await db.refresh(transicion)
        return transicion

    @staticmethod
    async def update_transicion(db: AsyncSession, id_transicion: UUID, data: TransicionUpdate) -> Transicion:
        stmt = select(Transicion).filter(Transicion.id_transicion == id_transicion)
        result = await db.execute(stmt)
        transicion = result.scalar_one_or_none()
        if not transicion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transición no encontrada")
        
        if data.reglas_avance is not None:
            transicion.reglas_avance = data.reglas_avance
            
        await db.commit()
        await db.refresh(transicion)
        return transicion

    # =================
    # Plantillas de Tareas
    # =================
    @staticmethod
    async def create_plantilla_tarea(db: AsyncSession, data: PlantillaTareaCreate) -> PlantillaTarea:
        await WorkflowAdminService.get_estado(db, data.id_estado)
        plantilla = PlantillaTarea(**data.model_dump())
        db.add(plantilla)
        await db.commit()
        await db.refresh(plantilla)
        return plantilla
