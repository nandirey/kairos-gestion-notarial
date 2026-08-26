from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging
from datetime import datetime

from app.schemas.workflow import WorkflowStep, WorkflowDefinitionBase, StepType

logger = logging.getLogger(__name__)

@dataclass
class CompilationResult:
    success: bool = False
    compiled_data: Optional[Dict[str, Any]] = None
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []

class WorkflowCompiler:
    """
    Compila un WorkflowDefinition en un CompiledWorkflow listo para ejecutar.
    """
    
    def __init__(self):
        self._validation_rules = [
            self._validate_start_node_exists,
            self._validate_reachable_nodes,
            self._validate_decision_branches,
        ]
    
    def _validate_json_schema(self, definition: Dict[str, Any]) -> bool:
        """Validación básica del JSON entrante"""
        required = ["pasos"]
        for field in required:
            if field not in definition:
                raise ValueError(f"Missing required field: {field}")
        
        if not isinstance(definition["pasos"], list):
            raise ValueError("'pasos' must be a list")
        
        if len(definition["pasos"]) == 0:
            raise ValueError("'pasos' cannot be empty")
        
        return True
    
    def compile(self, definition_dict: Dict[str, Any]) -> CompilationResult:
        """
        Compila una definición de workflow desde un dict JSON.
        """
        result = CompilationResult()
        
        try:
            self._validate_json_schema(definition_dict)
            definition = WorkflowDefinitionBase(**definition_dict)
        except Exception as e:
            result.success = False
            result.errors.append(f"Invalid schema: {str(e)}")
            return result
        
        logger.info(f"Compilando workflow: {definition.nombre}")
        
        # 1. Validación semántica
        for rule in self._validation_rules:
            if not rule(definition, result):
                return result
        
        # 2. Construir estructura compilada
        try:
            compiled = {
                "id": f"wf_{datetime.utcnow().timestamp()}",
                "nombre": definition.nombre,
                "version": 1,
                "pasos": [],
                "pasos_map": {},
                "start_step": None,
                "metadata": {
                    "compiled_at": datetime.utcnow().isoformat(),
                    "total_steps": len(definition.pasos)
                }
            }
            
            # 3. Compilar cada paso
            for step in definition.pasos:
                compiled_step = self._compile_step(step)
                compiled["pasos"].append(compiled_step)
                compiled["pasos_map"][step.id] = compiled_step
            
            # 4. Detectar paso inicial
            all_ids = {s.id for s in definition.pasos}
            referenced = set()
            for step in definition.pasos:
                referenced.update(self._get_next_steps(step))
            starts = list(all_ids - referenced)
            if starts:
                compiled["start_step"] = starts[0]
            
            result.success = True
            result.compiled_data = compiled
            
            logger.info(f"✅ Workflow compilado exitosamente: {definition.nombre}")
            
        except Exception as e:
            result.success = False
            result.errors.append(f"Compilation error: {str(e)}")
            logger.error(f"❌ Error compilando workflow: {e}")
        
        return result
    
    def _compile_step(self, step: WorkflowStep) -> Dict[str, Any]:
        """Compila un paso individual"""
        compiled = {
            "id": step.id,
            "nombre": step.nombre,
            "descripcion": step.descripcion,
            "tipo": step.tipo.value,
            "configuracion": step.configuracion,
            "siguiente": step.siguiente or [],
            "ejecutable": self._determine_executable(step)
        }
        
        if step.tipo == StepType.DECISION:
            compiled["branches"] = self._compile_decision_branches(step)
        
        return compiled
    
    def _determine_executable(self, step: WorkflowStep) -> str:
        executores = {
            StepType.HUMAN: "human_task_executor",
            StepType.AUTO: "auto_executor",
            StepType.DECISION: "decision_executor",
            StepType.FORM: "form_executor",
            StepType.PARALLEL: "parallel_executor"
        }
        return executores.get(step.tipo, "unknown_executor")
    
    def _compile_decision_branches(self, step: WorkflowStep) -> List[Dict[str, Any]]:
        config = step.configuracion
        branches = []
        if "condiciones" in config:
            for cond in config.get("condiciones", []):
                branches.append({
                    "condicion": cond.get("expresion", ""),
                    "siguiente": cond.get("siguiente", ""),
                    "label": cond.get("label", "Default")
                })
        return branches
    
    def _get_next_steps(self, step: WorkflowStep) -> List[str]:
        next_steps = []
        if step.siguiente:
            next_steps.extend(step.siguiente)
        if step.tipo == StepType.DECISION:
            for cond in step.configuracion.get("condiciones", []):
                next_id = cond.get("siguiente")
                if next_id:
                    next_steps.append(next_id)
        return next_steps
    
    # Validaciones Semánticas
    def _validate_no_cycles(self, definition: WorkflowDefinitionBase, result: CompilationResult) -> bool:
        visited = set()
        recursion_stack = set()
        
        def has_cycle(step_id: str) -> bool:
            visited.add(step_id)
            recursion_stack.add(step_id)
            step = next((s for s in definition.pasos if s.id == step_id), None)
            if not step:
                return False
            for next_id in self._get_next_steps(step):
                if next_id not in visited:
                    if has_cycle(next_id):
                        return True
                elif next_id in recursion_stack:
                    return True
            recursion_stack.remove(step_id)
            return False
        
        for step in definition.pasos:
            if step.id not in visited:
                if has_cycle(step.id):
                    result.errors.append("Cycle detected in workflow")
                    return False
        return True
    
    def _validate_start_node_exists(self, definition: WorkflowDefinitionBase, result: CompilationResult) -> bool:
        all_ids = {s.id for s in definition.pasos}
        referenced = set()
        for step in definition.pasos:
            referenced.update(self._get_next_steps(step))
        starts = all_ids - referenced
        if not starts:
            result.errors.append("No start node found (all nodes have predecessors)")
            return False
        return True
    
    def _validate_reachable_nodes(self, definition: WorkflowDefinitionBase, result: CompilationResult) -> bool:
        all_ids = {s.id for s in definition.pasos}
        referenced = set()
        for step in definition.pasos:
            referenced.update(self._get_next_steps(step))
        starts = all_ids - referenced
        
        reachable = set()
        queue = list(starts)
        while queue:
            current = queue.pop()
            if current in reachable:
                continue
            reachable.add(current)
            step = next((s for s in definition.pasos if s.id == current), None)
            if step:
                queue.extend(self._get_next_steps(step))
        
        unreachable = all_ids - reachable
        if unreachable:
            result.errors.append(f"Unreachable nodes: {unreachable}")
            return False
        return True
    
    def _validate_decision_branches(self, definition: WorkflowDefinitionBase, result: CompilationResult) -> bool:
        for step in definition.pasos:
            if step.tipo == StepType.DECISION:
                config = step.configuracion
                if "condiciones" not in config:
                    result.errors.append(f"Decision step '{step.id}' missing 'condiciones'")
                    return False
                all_ids = {s.id for s in definition.pasos}
                for cond in config.get("condiciones", []):
                    next_id = cond.get("siguiente")
                    if next_id and next_id not in all_ids:
                        result.errors.append(f"Decision step '{step.id}' references invalid step '{next_id}'")
                        return False
        return True
