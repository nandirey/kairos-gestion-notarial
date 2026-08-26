from typing import Dict, Any
from backend.app.workflow.domain.models import NodeExecution, NodeType, ValidateNode, DecisionNode

class PureNodeExecutor:
    """
    C3-D: Pure Execution logic.
    Handles VALIDATE and DECISION nodes which are side-effect free and deterministic.
    """
    
    @staticmethod
    def execute_validate(node: ValidateNode, execution: NodeExecution) -> Dict[str, Any]:
        """
        Executes a VALIDATE node. 
        In a real scenario, compares execution.input_data against node.schema_required.
        Returns the validated payload or raises an error.
        """
        # Simplification: Assume input data is valid if it matches some heuristic or just return it
        return {"validated": True, "data": execution.input_data}
        
    @staticmethod
    def execute_decision(node: DecisionNode, execution: NodeExecution) -> Dict[str, Any]:
        """
        Executes a DECISION node.
        Delegates to Decision Engine (C1) in the future.
        For now, evaluates a simple mock policy.
        """
        # Simplification: return a hardcoded outcome path based on policy
        if node.decision_policy == "DOCUMENT_COMPLETENESS":
            # Just an example of deterministic evaluation
            outcome = "YES" if execution.input_data.get("is_complete") else "NO"
            next_node = node.on.get(outcome)
            return {"outcome": outcome, "resolved_next": next_node}
            
        return {"outcome": "DEFAULT", "resolved_next": node.next}

    @classmethod
    def execute(cls, node, execution: NodeExecution) -> Dict[str, Any]:
        """Routes to the appropriate pure executor based on node type."""
        if node.type == NodeType.VALIDATE:
            return cls.execute_validate(node, execution)
        elif node.type == NodeType.DECISION:
            return cls.execute_decision(node, execution)
        else:
            raise ValueError(f"PureNodeExecutor cannot execute node type: {node.type}")
