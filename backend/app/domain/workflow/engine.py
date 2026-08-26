import uuid
from typing import Dict, Any, Optional
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.models.workflow_instance import WorkflowInstance
from app.models.protocolo import Protocolo
from app.models.core import Expediente

from app.domain.workflow.services.workflow_compiler import WorkflowCompiler
from app.domain.workflow.services.step_executors import StepExecutorRegistry
from app.domain.workflow.services.event_bus import LocalEventBus, DomainEvent
from app.domain.workflow.value_objects.workflow_context import WorkflowContext, WorkflowActor
from app.domain.workflow.value_objects.step_result import StepStatus

class EngineError(Exception):
    pass

class WorkflowEngine:
    def __init__(self, db: AsyncSession, event_bus: LocalEventBus):
        self.db = db
        self.event_bus = event_bus
        self.executor_registry = StepExecutorRegistry()
        self.compiler = WorkflowCompiler()

    async def start_instance(self, expediente_id: uuid.UUID, actor: Optional[WorkflowActor] = None) -> uuid.UUID:
        result = await self.db.execute(select(Expediente).where(Expediente.id_expediente == expediente_id))
        expediente = result.scalars().first()
        if not expediente or not expediente.id_protocolo:
            raise EngineError("Expediente not found or missing protocol")
            
        result = await self.db.execute(select(Protocolo).where(Protocolo.id_protocolo == expediente.id_protocolo))
        protocolo = result.scalars().first()
        if not protocolo:
            raise EngineError("Protocol not found")
            
        compiled = self.compiler.compile(protocolo.pasos)
        
        # Start at the first step
        first_step = compiled.definition.pasos[0] if compiled.definition.pasos else None
        
        instance = WorkflowInstance(
            id_protocolo=protocolo.id_protocolo,
            protocolo_version=protocolo.version,
            status="EJECUTANDO",
            current_step_id=first_step.id if first_step else None,
            variables={}
        )
        self.db.add(instance)
        self.db.flush()
        
        expediente.id_workflow_instance = instance.id_workflow_instance
        expediente.version_protocolo = protocolo.version
        
        self.event_bus.publish(DomainEvent(
            event_type="WorkflowStarted",
            instance_id=str(instance.id_workflow_instance),
            expediente_id=str(expediente_id),
            payload={"protocolo_version": instance.protocolo_version}
        ))
        
        await self.db.commit()
        
        if instance.current_step_id:
            await self.advance_machine(instance.id_workflow_instance, actor)
            
        return instance.id_workflow_instance

    async def advance_machine(self, instance_id: uuid.UUID, actor: Optional[WorkflowActor] = None) -> None:
        """
        State machine core loop.
        LOAD -> EVALUATE -> EXECUTE -> UPDATE -> EMIT
        """
        result = await self.db.execute(select(WorkflowInstance).where(WorkflowInstance.id_workflow_instance == instance_id))
        instance = result.scalars().first()
        if not instance:
            raise EngineError("Instance not found")
            
        if instance.status not in ["EJECUTANDO", "PENDIENTE"]:
            return
            
        result = await self.db.execute(
            select(Protocolo).where(
                Protocolo.id_protocolo == instance.id_protocolo, 
                Protocolo.version == instance.protocolo_version
            )
        )
        protocolo = result.scalars().first()
        
        if not protocolo:
            # Fallback to current if version logic is mocked
            result = await self.db.execute(select(Protocolo).where(Protocolo.id_protocolo == instance.id_protocolo))
            protocolo = result.scalars().first()
            
        compiled = self.compiler.compile(protocolo.pasos)
        
        result = await self.db.execute(select(Expediente).where(Expediente.id_workflow_instance == instance_id))
        expediente = result.scalars().first()
        expediente_id = expediente.id_expediente if expediente else None
        
        while instance.current_step_id and instance.status == "EJECUTANDO":
            step = compiled.get_step(instance.current_step_id)
            executor = self.executor_registry.get_executor(step)
            
            context = WorkflowContext(
                instance_id=instance.id_workflow_instance,
                execution_id=uuid.uuid4(),
                expediente_id=expediente_id,
                variables=instance.variables,
                current_step=step,
                actor=actor
            )
            
            result = executor.execute(step, context)
            
            if result.status == StepStatus.WAITING:
                instance.status = "WAITING"
                self.event_bus.publish(DomainEvent(
                    event_type="WorkflowWaiting",
                    instance_id=str(instance.id_workflow_instance),
                    expediente_id=str(expediente_id),
                    payload={"step_id": step.id, "reason": result.reason}
                ))
                break
                
            elif result.status == StepStatus.COMPLETED:
                self.event_bus.publish(DomainEvent(
                    event_type="WorkflowStepCompleted",
                    instance_id=str(instance.id_workflow_instance),
                    expediente_id=str(expediente_id),
                    payload={"step_id": step.id}
                ))
                
                # Advance sequentially if no next_step_id provided
                if result.next_step_id:
                    instance.current_step_id = result.next_step_id
                else:
                    # Find next sequential step
                    idx = next((i for i, s in enumerate(compiled.definition.pasos) if s.id == step.id), -1)
                    if idx >= 0 and idx < len(compiled.definition.pasos) - 1:
                        instance.current_step_id = compiled.definition.pasos[idx + 1].id
                    else:
                        instance.current_step_id = None
                        instance.status = "COMPLETADO"
                        instance.completed_at = datetime.utcnow()
                        self.event_bus.publish(DomainEvent(
                            event_type="WorkflowCompleted",
                            instance_id=str(instance.id_workflow_instance),
                            expediente_id=str(expediente_id),
                            payload={}
                        ))
                        break

            elif result.status == StepStatus.FAILED:
                instance.status = "ERROR"
                self.event_bus.publish(DomainEvent(
                    event_type="WorkflowStepFailed",
                    instance_id=str(instance.id_workflow_instance),
                    expediente_id=str(expediente_id),
                    payload={"step_id": step.id, "error": result.error}
                ))
                break
                
        # Save state changes
        await self.db.commit()

    async def complete_step(self, instance_id: uuid.UUID, step_id: str, variables: Dict[str, Any], actor: Optional[WorkflowActor] = None) -> None:
        """
        Completes a human task step, updates variables, and resumes the machine.
        """
        result = await self.db.execute(select(WorkflowInstance).where(WorkflowInstance.id_workflow_instance == instance_id))
        instance = result.scalars().first()
        if not instance:
            raise EngineError("Instance not found")
            
        if instance.status != "WAITING":
            raise EngineError(f"Cannot complete step. Instance is not WAITING, it is {instance.status}")
            
        if instance.current_step_id != step_id:
            raise EngineError(f"Expected step {instance.current_step_id}, got {step_id}")
            
        # Update variables
        current_vars = dict(instance.variables)
        current_vars.update(variables)
        instance.variables = current_vars
        
        # Advance to next sequential step or let logic decide? 
        # For a human task, finishing it usually means we are done with it and need to advance.
        
        # Resolve next step
        result = await self.db.execute(select(Protocolo).where(Protocolo.id_protocolo == instance.id_protocolo))
        protocolo = result.scalars().first()
        compiled = self.compiler.compile(protocolo.pasos)
        
        idx = next((i for i, s in enumerate(compiled.definition.pasos) if s.id == step_id), -1)
        if idx >= 0 and idx < len(compiled.definition.pasos) - 1:
            instance.current_step_id = compiled.definition.pasos[idx + 1].id
        else:
            instance.current_step_id = None
            instance.status = "COMPLETADO"
            instance.completed_at = datetime.utcnow()
        
        if instance.status != "COMPLETADO":
            instance.status = "EJECUTANDO"
            
        result = await self.db.execute(select(Expediente).where(Expediente.id_workflow_instance == instance_id))
        expediente = result.scalars().first()
        expediente_id = expediente.id_expediente if expediente else None
        
        self.event_bus.publish(DomainEvent(
            event_type="WorkflowStepCompleted",
            instance_id=str(instance.id_workflow_instance),
            expediente_id=str(expediente_id),
            payload={"step_id": step_id, "actor": actor.dict() if actor else None}
        ))
        
        await self.db.commit()
        
        if instance.status == "EJECUTANDO":
            await self.advance_machine(instance.id_workflow_instance, actor)
