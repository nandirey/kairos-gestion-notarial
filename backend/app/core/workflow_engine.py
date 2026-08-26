from typing import Dict, Any, Optional, List
from uuid import UUID, uuid4
from datetime import datetime
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.workflow_instance import WorkflowInstance
from app.models.workflow_definition import CompiledWorkflow
from app.core.workflow_context import WorkflowContext, WorkflowActor, WorkflowStep
from app.core.step_result import StepResult, StepStatus

logger = logging.getLogger(__name__)

class WorkflowEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._step_executors = {}
        self._register_executors()
    
    def _register_executors(self):
        self._step_executors = {
            "human": self._execute_human_step,
            "auto": self._execute_auto_step,
            "decision": self._execute_decision_step,
            "form": self._execute_form_step,
        }
    
    async def start(
        self,
        compiled_workflow_id: UUID,
        expediente_id: Optional[UUID] = None,
        initial_variables: Optional[Dict[str, Any]] = None
    ) -> WorkflowInstance:
        logger.info(f"🚀 Starting workflow instance for compiled: {compiled_workflow_id}")
        
        compiled = await self._get_compiled_workflow(compiled_workflow_id)
        if not compiled:
            raise ValueError(f"Compiled workflow not found: {compiled_workflow_id}")
        
        compiled_data = compiled.compiled_data
        start_step_id = compiled_data.get("start_step")
        if not start_step_id:
            raise ValueError("No start step defined in workflow")
        
        instance = WorkflowInstance(
            id_workflow_instance=uuid4(),
            compiled_workflow_id=compiled_workflow_id,
            expediente_id=expediente_id,
            current_step_id=start_step_id,
            status="STARTED",
            variables=initial_variables or {},
            paso_actual_orden=1,
            started_at=datetime.utcnow()
        )
        
        self.db.add(instance)
        await self.db.commit()
        await self.db.refresh(instance)
        
        from app.analytics.infrastructure.event_store import EventStore
        EventStore.record_event(
            db=self.db,
            event_type="WorkflowStarted",
            aggregate_type="workflow",
            aggregate_id=instance.id_workflow_instance,
            user_id=None,
            payload={
                "expediente_id": str(expediente_id) if expediente_id else None,
                "start_step_id": start_step_id
            }
        )
        
        logger.info(f"✅ Workflow instance created: {instance.id_workflow_instance}")
        
        await self._execute_step(instance.id_workflow_instance)
        return instance
    
    async def abort(self, instance_id: UUID) -> Dict[str, Any]:
        """
        Aborta una instancia de workflow en ejecución.
        """
        instance = await self._get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance not found: {instance_id}")
        
        instance.status = "ABORTED"
        instance.completed_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(instance)
        
        logger.info(f"Workflow instance {instance_id} aborted")
        
        return {
            "status": "ABORTED",
            "instance_id": instance.id_workflow_instance,
            "message": "Workflow aborted successfully"
        }
    
    async def complete_step(
        self,
        instance_id: UUID,
        variables: Optional[Dict[str, Any]] = None,
        actor: Optional[WorkflowActor] = None
    ) -> Dict[str, Any]:
        logger.info(f"📝 Completing step for instance: {instance_id}")
        
        instance = await self._get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance not found: {instance_id}")
        
        if instance.status != "WAITING":
            raise ValueError(f"Instance is not waiting. Current status: {instance.status}")
        
        if variables:
            # We need to explicitly copy/update for SQLAlchemy to detect JSONB mutation sometimes
            new_vars = dict(instance.variables)
            new_vars.update(variables)
            instance.variables = new_vars
        
        return await self._execute_step(instance_id, actor, action="complete")
    
    async def get_status(self, instance_id: UUID) -> Dict[str, Any]:
        instance = await self._get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance not found: {instance_id}")
        
        compiled = await self._get_compiled_workflow(instance.compiled_workflow_id)
        compiled_data = compiled.compiled_data
        
        pasos = compiled_data.get("pasos", [])
        start_step = compiled_data.get("start_step")
        
        current_step = None
        if instance.current_step_id:
            current_step = next(
                (p for p in pasos if p.get("id") == instance.current_step_id),
                None
            )
        
        timeline = self._build_timeline(pasos, start_step, instance.current_step_id)
        
        return {
            "instance_id": instance.id_workflow_instance,
            "status": instance.status,
            "current_step": current_step,
            "variables": instance.variables,
            "started_at": instance.started_at.isoformat(),
            "completed_at": instance.completed_at.isoformat() if instance.completed_at else None,
            "updated_at": instance.updated_at.isoformat() if instance.updated_at else None,
            "pasos": pasos,
            "start_step": start_step,
            "timeline": timeline
        }
    
    def _build_timeline(self, pasos: List[Dict], start_step: str, current_step_id: str) -> List[Dict]:
        if not pasos:
            return []
        
        pasos_map = {p.get("id"): p for p in pasos}
        timeline = []
        visited = set()
        queue = [start_step]
        
        while queue:
            step_id = queue.pop(0)
            if step_id in visited or step_id not in pasos_map:
                continue
            
            visited.add(step_id)
            step = pasos_map[step_id]
            
            is_current = step_id == current_step_id
            is_completed = not is_current and step_id in self._get_completed_steps(current_step_id, pasos_map)
            
            timeline.append({
                "id": step_id,
                "nombre": step.get("nombre", "Sin nombre"),
                "descripcion": step.get("descripcion"),
                "tipo": step.get("tipo"),
                "es_actual": is_current,
                "es_completado": is_completed,
                "siguiente": step.get("siguiente", []),
                "configuracion": step.get("configuracion", {})
            })
            
            for next_id in step.get("siguiente", []):
                if next_id not in visited:
                    queue.append(next_id)
        
        return timeline

    def _get_completed_steps(self, current_step_id: str, pasos_map: Dict) -> set:
        completed = set()
        for step_id, step in pasos_map.items():
            if step_id != current_step_id:
                if current_step_id in step.get("siguiente", []):
                    completed.add(step_id)
        return completed
    
    async def _execute_step(
        self,
        instance_id: UUID,
        actor: Optional[WorkflowActor] = None,
        action: str = "execute"
    ) -> Dict[str, Any]:
        logger.info(f"⚙️ Executing step for instance: {instance_id}")
        
        instance = await self._get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance not found: {instance_id}")
        
        compiled = await self._get_compiled_workflow(instance.compiled_workflow_id)
        compiled_data = compiled.compiled_data
        
        step_id = instance.current_step_id
        if not step_id:
            raise ValueError("No current step set")
        
        step_data = compiled_data.get("pasos_map", {}).get(step_id)
        if not step_data:
            raise ValueError(f"Step not found: {step_id}")
        
        context = WorkflowContext(
            instance_id=instance.id_workflow_instance,
            execution_id=uuid4(),
            expediente_id=instance.expediente_id,
            variables=instance.variables,
            current_step=WorkflowStep(
                id=step_data["id"],
                nombre=step_data["nombre"],
                descripcion=step_data.get("descripcion"),
                tipo=step_data["tipo"],
                configuracion=step_data.get("configuracion", {}),
                siguiente=step_data.get("siguiente", [])
            ),
            actor=actor,
            action=action
        )
        
        executor = self._step_executors.get(step_data["tipo"])
        if not executor:
            raise ValueError(f"Unknown step type: {step_data['tipo']}")
        
        result = await executor(context)
        return await self._process_step_result(instance, result, compiled_data, actor)

    async def _process_step_result(
        self,
        instance: WorkflowInstance,
        result: StepResult,
        compiled_data: Dict[str, Any],
        actor: Optional[WorkflowActor] = None
    ) -> Dict[str, Any]:
        from app.analytics.infrastructure.event_store import EventStore
        user_id = actor.user_id if actor else None
        
        if result.status == StepStatus.COMPLETED:
            EventStore.record_event(
                db=self.db,
                event_type="WorkflowStepCompleted",
                aggregate_type="workflow",
                aggregate_id=instance.id_workflow_instance,
                user_id=user_id,
                payload={
                    "expediente_id": str(instance.expediente_id) if instance.expediente_id else None,
                    "step_id": instance.current_step_id
                }
            )
            
            next_step_id = result.next_step_id
            if next_step_id:
                instance.current_step_id = next_step_id
                instance.status = "RUNNING"
                instance.paso_actual_orden = (instance.paso_actual_orden or 0) + 1
                instance.updated_at = datetime.utcnow()
                await self.db.commit()
                return await self._execute_step(instance.id_workflow_instance)
            else:
                instance.status = "COMPLETED"
                instance.completed_at = datetime.utcnow()
                instance.updated_at = datetime.utcnow()
                await self.db.commit()
                
                EventStore.record_event(
                    db=self.db,
                    event_type="WorkflowCompleted",
                    aggregate_type="workflow",
                    aggregate_id=instance.id_workflow_instance,
                    user_id=user_id,
                    payload={
                        "expediente_id": str(instance.expediente_id) if instance.expediente_id else None
                    }
                )
                
                return {
                    "status": "COMPLETED",
                    "instance_id": instance.id_workflow_instance,
                    "message": "Workflow completed successfully"
                }
        
        elif result.status == StepStatus.WAITING:
            instance.status = "WAITING"
            instance.updated_at = datetime.utcnow()
            await self.db.commit()
            
            EventStore.record_event(
                db=self.db,
                event_type="WorkflowWaiting",
                aggregate_type="workflow",
                aggregate_id=instance.id_workflow_instance,
                user_id=user_id,
                payload={
                    "expediente_id": str(instance.expediente_id) if instance.expediente_id else None,
                    "step_id": instance.current_step_id,
                    "reason": result.reason
                }
            )
            
            return {
                "status": "WAITING",
                "instance_id": instance.id_workflow_instance,
                "current_step": instance.current_step_id,
                "message": result.reason or "Waiting for user action"
            }
        
        elif result.status == StepStatus.FAILED:
            instance.status = "FAILED"
            instance.updated_at = datetime.utcnow()
            await self.db.commit()
            
            EventStore.record_event(
                db=self.db,
                event_type="WorkflowStepFailed",
                aggregate_type="workflow",
                aggregate_id=instance.id_workflow_instance,
                user_id=user_id,
                payload={
                    "expediente_id": str(instance.expediente_id) if instance.expediente_id else None,
                    "step_id": instance.current_step_id,
                    "error": result.error
                }
            )
            
            return {
                "status": "FAILED",
                "instance_id": instance.id_workflow_instance,
                "error": result.error or "Step execution failed"
            }
        
        return {
            "status": "UNKNOWN",
            "instance_id": instance.id_workflow_instance,
            "message": "Unexpected step result"
        }
    
    async def _execute_human_step(self, context: WorkflowContext) -> StepResult:
        logger.info(f"👤 Human step: {context.current_step.nombre}")
        if context.action == "complete":
            return StepResult(
                status=StepStatus.COMPLETED,
                next_step_id=context.current_step.siguiente[0] if context.current_step.siguiente else None,
                reason="Human action completed"
            )
        return StepResult(
            status=StepStatus.WAITING,
            reason=f"Waiting for user action on: {context.current_step.nombre}"
        )
    
    async def _execute_auto_step(self, context: WorkflowContext) -> StepResult:
        logger.info(f"🤖 Auto step: {context.current_step.nombre}")
        return StepResult(
            status=StepStatus.COMPLETED,
            next_step_id=context.current_step.siguiente[0] if context.current_step.siguiente else None,
            reason="Auto step completed"
        )
    
    async def _execute_decision_step(self, context: WorkflowContext) -> StepResult:
        logger.info(f"🔀 Decision step: {context.current_step.nombre}")
        config = context.current_step.configuracion
        conditions = config.get("condiciones", [])
        for cond in conditions:
            expresion = cond.get("expresion", "")
            if await self._evaluate_condition(expresion, context.variables):
                return StepResult(
                    status=StepStatus.COMPLETED,
                    next_step_id=cond.get("siguiente"),
                    reason=f"Condition '{expresion}' met"
                )
        return StepResult(
            status=StepStatus.COMPLETED,
            next_step_id=context.current_step.siguiente[0] if context.current_step.siguiente else None,
            reason="Default condition"
        )
    
    async def _execute_form_step(self, context: WorkflowContext) -> StepResult:
        logger.info(f"📝 Form step: {context.current_step.nombre}")
        config = context.current_step.configuracion
        fields = config.get("fields", [])
        for field in fields:
            field_name = field.get("name")
            if not context.variables.get(field_name):
                return StepResult(
                    status=StepStatus.WAITING,
                    reason=f"Field '{field_name}' requires user input"
                )
        return StepResult(
            status=StepStatus.COMPLETED,
            next_step_id=context.current_step.siguiente[0] if context.current_step.siguiente else None,
            reason="Form completed"
        )
    
    async def _evaluate_condition(self, expresion: str, variables: Dict[str, Any]) -> bool:
        try:
            for key, value in variables.items():
                expresion = expresion.replace(f"{{{key}}}", str(value))
            return bool(eval(expresion))
        except Exception as e:
            logger.error(f"Error evaluating condition '{expresion}': {e}")
            return False
    
    async def _get_instance(self, instance_id: UUID) -> Optional[WorkflowInstance]:
        result = await self.db.execute(
            select(WorkflowInstance).where(WorkflowInstance.id_workflow_instance == instance_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_compiled_workflow(self, compiled_id: UUID) -> Optional[CompiledWorkflow]:
        result = await self.db.execute(
            select(CompiledWorkflow).where(CompiledWorkflow.id == compiled_id)
        )
        return result.scalar_one_or_none()
