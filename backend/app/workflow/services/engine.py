import json
from typing import Dict, Any, Optional
from backend.app.workflow.domain.models import (
    WorkflowInstance, 
    WorkflowVersion, 
    NodeType, 
    InstanceState, 
    NodeExecution,
    NodeExecutionState,
    NodeExecutionMode
)
from backend.app.workflow.domain.events import WorkflowEvent, WorkflowEventType
from backend.app.workflow.services.state_machine import WorkflowStateMachine
from backend.app.workflow.services.pure_executor import PureNodeExecutor
from backend.app.workflow.services.effectful_executor import EffectfulNodeExecutor

class WorkflowEngine:
    """
    Core orchestrator for KAIROS workflows.
    Responsible for event-driven progression, strict tenant isolation, 
    and safe DSL interpretation.
    """
    
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        
    def _verify_tenant(self, instance: WorkflowInstance, version: WorkflowVersion):
        """Strict tenant isolation check."""
        if instance.tenant_id != self.tenant_id or version.tenant_id != self.tenant_id:
            raise ValueError("Tenant violation: Workflow access denied.")
            
    def _verify_integrity(self, instance: WorkflowInstance, version: WorkflowVersion):
        """Ensures the JSON DSL hasn't been maliciously altered (QG-C48)."""
        current_hash = version.generate_definition_hash()
        if current_hash != instance.workflow_definition_hash:
            raise RuntimeError("Workflow Integrity Violation: The underlying definition has changed.")
            
    def _parse_nodes(self, version: WorkflowVersion) -> Dict[str, Dict[str, Any]]:
        """Parses nodes cleanly. Does not use eval or exec (DSL Safety)."""
        nodes_by_id = {}
        for node in version.nodes:
            if not isinstance(node, dict) or "id" not in node or "type" not in node:
                raise ValueError("Invalid DSL node structure.")
            nodes_by_id[node["id"]] = node
        return nodes_by_id
        
    def process_event(self, event: WorkflowEvent, instance: WorkflowInstance, version: WorkflowVersion, node_execution: Optional[NodeExecution] = None) -> Optional[WorkflowEvent]:
        """
        C3-C: Event Processor.
        Receives an event, applies state transition, and potentially emits the next event.
        """
        self._verify_tenant(instance, version)
        self._verify_integrity(instance, version)
        
        nodes_by_id = self._parse_nodes(version)
        
        # Apply state transition
        if not node_execution:
            WorkflowStateMachine.apply_instance_transition(instance, event)
        else:
            WorkflowStateMachine.apply_node_transition(node_execution, event)
            
        # Emit next event based on current state and node type
        if event.event_type == WorkflowEventType.WORKFLOW_STARTED:
            return self._emit_node_ready(instance, version)
            
        elif event.event_type == WorkflowEventType.NODE_READY and node_execution:
            # Transition to STARTED
            return self._create_event(WorkflowEventType.NODE_STARTED, instance, node_execution)
            
        elif event.event_type == WorkflowEventType.NODE_STARTED and node_execution:
            # Route to appropriate executor
            node_def = nodes_by_id.get(node_execution.node_id)
            if not node_def:
                raise ValueError(f"Node {node_execution.node_id} not found in definition.")
                
            # Instantiate node model (simplified)
            # In a real scenario, parse into specific ValidateNode/DecisionNode via pydantic
            mode = NodeType(node_def["type"]).mode
            
            if mode == NodeExecutionMode.PURE:
                # C3-D: Pure Execution
                from backend.app.workflow.domain.models import ValidateNode, DecisionNode
                if node_def["type"] == NodeType.VALIDATE:
                    model = ValidateNode(**node_def)
                else:
                    model = DecisionNode(**node_def)
                    
                output = PureNodeExecutor.execute(model, node_execution)
                node_execution.output_data = output
                
                return self._create_event(WorkflowEventType.NODE_COMPLETED, instance, node_execution, payload=output)
                
            elif mode == NodeExecutionMode.EFFECTFUL:
                # C3-E: Effectful Execution
                from backend.app.workflow.domain.models import ActionNode
                model = ActionNode(**node_def)
                
                # Pass instance_hash for idempotency key generation
                instance_hash = instance.generate_instance_hash()
                output = EffectfulNodeExecutor.execute(model, node_execution, instance_hash)
                node_execution.output_data = output
                
                return self._create_event(WorkflowEventType.NODE_COMPLETED, instance, node_execution, payload=output)
                
            elif mode == NodeExecutionMode.CONTROL:
                # C3-F: WAIT Control Node
                from backend.app.workflow.domain.models import WaitNode, EndNode
                if node_def["type"] == NodeType.WAIT:
                    # Persist WAITING state and halt. No NODE_COMPLETED is emitted here.
                    # The external event will resume this execution.
                    node_execution.status = NodeExecutionState.WAITING
                    instance.status = InstanceState.WAITING
                    return None
                elif node_def["type"] == NodeType.END:
                    # Workflow is complete
                    instance.status = InstanceState.COMPLETED
                    return self._create_event(WorkflowEventType.NODE_COMPLETED, instance, node_execution, payload={"workflow_completed": True})
                
        return None

    def _emit_node_ready(self, instance: WorkflowInstance, version: WorkflowVersion) -> WorkflowEvent:
        """Helper to find the first node and emit NODE_READY."""
        # For simplicity, assuming the first node in the list is the start node
        first_node = version.nodes[0]
        # In a real scenario, NodeExecution would be created and persisted here
        return self._create_event(WorkflowEventType.NODE_READY, instance, None, payload={"next_node": first_node["id"]})
        
    def _create_event(self, event_type: WorkflowEventType, instance: WorkflowInstance, execution: Optional[NodeExecution] = None, payload: Dict = None) -> WorkflowEvent:
        # Simplification: sequence and event_id would be generated by DB sequence
        return WorkflowEvent(
            event_id="evt_generated",
            event_type=event_type,
            workflow_instance_id=instance.instance_id,
            node_execution_id=execution.execution_id if execution else None,
            sequence=1, # Mock sequence
            timestamp="2026-08-26T12:00:00Z",
            payload=payload or {}
        )
