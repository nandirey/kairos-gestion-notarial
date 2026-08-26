from typing import Optional
from backend.app.workflow.domain.models import (
    WorkflowInstance, 
    InstanceState, 
    NodeExecution, 
    NodeExecutionState,
    NodeExecutionMode,
    NodeType
)
from backend.app.workflow.domain.events import WorkflowEvent, WorkflowEventType

class WorkflowStateMachine:
    """
    C3-B: Strict event-driven state transitions.
    No transition can occur without a valid justifying event.
    """
    
    @staticmethod
    def apply_instance_transition(instance: WorkflowInstance, event: WorkflowEvent) -> None:
        if event.event_type == WorkflowEventType.WORKFLOW_STARTED:
            if instance.status != InstanceState.PENDING:
                raise ValueError("Invalid transition: WORKFLOW_STARTED only valid from PENDING")
            instance.status = InstanceState.RUNNING
            
        elif event.event_type == WorkflowEventType.NODE_FAILED: # Simplification for now
            # In a real scenario, this would depend on retry policies
            instance.status = InstanceState.FAILED
            
        # WAIT and COMPLETED will be handled as specific events arrive
    
    @staticmethod
    def apply_node_transition(execution: NodeExecution, event: WorkflowEvent) -> None:
        if event.event_type == WorkflowEventType.NODE_STARTED:
            if execution.status != NodeExecutionState.PENDING:
                raise ValueError("Invalid transition: NODE_STARTED only valid from PENDING")
            execution.status = NodeExecutionState.EXECUTING
            
        elif event.event_type == WorkflowEventType.NODE_COMPLETED:
            if execution.status != NodeExecutionState.EXECUTING:
                raise ValueError("Invalid transition: NODE_COMPLETED only valid from EXECUTING")
            execution.status = NodeExecutionState.COMPLETED
            
        elif event.event_type == WorkflowEventType.NODE_FAILED:
            if execution.status != NodeExecutionState.EXECUTING:
                raise ValueError("Invalid transition: NODE_FAILED only valid from EXECUTING")
            execution.status = NodeExecutionState.FAILED
            
        # The append-only event is recorded
        from backend.app.workflow.domain.models import NodeExecutionEvent
        execution.events.append(NodeExecutionEvent(
            event_id=event.event_id,
            execution_id=execution.execution_id,
            status=execution.status,
            timestamp=event.timestamp,
            payload=event.payload
        ))

    @staticmethod
    def can_replay(execution: NodeExecution) -> bool:
        """
        C3-G: The Replay Contract boundary.
        Determines if a node can be safely replayed (re-executed).
        """
        mode = execution.node_type.mode
        if mode == NodeExecutionMode.PURE:
            return True # Pure nodes (VALIDATE, DECISION) can be safely replayed
        elif mode == NodeExecutionMode.EFFECTFUL:
            return False # Effectful nodes (ACTION) require checking C2 ExecutionRecord
        elif mode == NodeExecutionMode.CONTROL:
            return False # Control nodes (WAIT, END) require specific handling
        
        return False
