from typing import Protocol, Dict
from app.domain.workflow.entities.workflow_definition import WorkflowStep
from app.domain.workflow.value_objects.workflow_context import WorkflowContext
from app.domain.workflow.value_objects.step_result import StepResult, StepStatus
from app.domain.workflow.services.rules_engine import RulesEngineAdapter

class StepExecutor(Protocol):
    def can_execute(self, step: WorkflowStep) -> bool:
        ...

    def execute(self, step: WorkflowStep, context: WorkflowContext) -> StepResult:
        ...

class PasoExecutor:
    def can_execute(self, step: WorkflowStep) -> bool:
        return step.type == "paso"
        
    def execute(self, step: WorkflowStep, context: WorkflowContext) -> StepResult:
        return StepResult(status=StepStatus.WAITING, reason="Waiting for human interaction")

class FormularioExecutor:
    def can_execute(self, step: WorkflowStep) -> bool:
        return step.type == "formulario"
        
    def execute(self, step: WorkflowStep, context: WorkflowContext) -> StepResult:
        return StepResult(status=StepStatus.WAITING, reason="Waiting for form submission")

class DocumentoExecutor:
    def can_execute(self, step: WorkflowStep) -> bool:
        return step.type == "documento"
        
    def execute(self, step: WorkflowStep, context: WorkflowContext) -> StepResult:
        return StepResult(status=StepStatus.WAITING, reason="Waiting for document upload")

class DecisionExecutor:
    def __init__(self):
        self.rules_engine = RulesEngineAdapter()
        
    def can_execute(self, step: WorkflowStep) -> bool:
        return step.type == "decision"
        
    def execute(self, step: WorkflowStep, context: WorkflowContext) -> StepResult:
        if not step.branches:
            return StepResult(status=StepStatus.FAILED, error="Decision step has no branches")
            
        for branch in step.branches:
            if self.rules_engine.evaluate(branch.condition, context.variables):
                return StepResult(status=StepStatus.COMPLETED, next_step_id=branch.next_step_id)
                
        return StepResult(status=StepStatus.FAILED, error="No branch condition met")

class StepExecutorRegistry:
    def __init__(self):
        self._executors = [
            PasoExecutor(),
            FormularioExecutor(),
            DocumentoExecutor(),
            DecisionExecutor()
        ]
        
    def get_executor(self, step: WorkflowStep) -> StepExecutor:
        for executor in self._executors:
            if executor.can_execute(step):
                return executor
        raise ValueError(f"No executor found for step type: {step.type}")
        
    def register(self, executor: StepExecutor) -> None:
        self._executors.append(executor)
