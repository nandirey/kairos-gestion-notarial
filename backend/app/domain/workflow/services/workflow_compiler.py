from typing import Dict, Any, List
from app.domain.workflow.entities.workflow_definition import WorkflowDefinition, WorkflowStep

class WorkflowCompilationError(Exception):
    pass

class CompiledWorkflow:
    def __init__(self, definition: WorkflowDefinition):
        self.definition = definition
        self._steps_by_id: Dict[str, WorkflowStep] = {step.id: step for step in definition.pasos}
        
    def get_step(self, step_id: str) -> WorkflowStep:
        step = self._steps_by_id.get(step_id)
        if not step:
            raise WorkflowCompilationError(f"Step {step_id} not found in compiled workflow")
        return step

class WorkflowCompiler:
    @staticmethod
    def compile(json_data: Dict[str, Any]) -> CompiledWorkflow:
        try:
            definition = WorkflowDefinition(**json_data)
        except Exception as e:
            raise WorkflowCompilationError(f"Schema validation failed: {e}")
            
        # Semantic validation
        step_ids = set()
        for step in definition.pasos:
            if step.id in step_ids:
                raise WorkflowCompilationError(f"Duplicate step ID found: {step.id}")
            step_ids.add(step.id)
            
        # Validate branch references
        for step in definition.pasos:
            if step.branches:
                for branch in step.branches:
                    if branch.next_step_id not in step_ids:
                        raise WorkflowCompilationError(
                            f"Branch '{branch.id}' in step '{step.id}' references "
                            f"unknown next_step_id '{branch.next_step_id}'"
                        )
                        
        return CompiledWorkflow(definition)
