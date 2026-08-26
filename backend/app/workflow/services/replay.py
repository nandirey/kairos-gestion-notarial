from typing import List, Dict, Any, Optional
from backend.app.workflow.domain.events import WorkflowEvent, WorkflowEventType
from backend.app.workflow.domain.models import (
    WorkflowInstance, 
    WorkflowVersion, 
    NodeExecutionState,
    NodeExecutionMode,
    InstanceState,
    NodeType
)
from backend.app.workflow.services.state_machine import WorkflowStateMachine

class ReplayEngine:
    """
    C3-G: Replay Contract.
    Rebuilds the state of a workflow instance from its event history.
    Crucial for Forensic Audit and Crash Recovery.
    """
    
    @staticmethod
    def replay(instance: WorkflowInstance, version: WorkflowVersion, events: List[WorkflowEvent]) -> WorkflowInstance:
        """
        Reconstructs the instance state by replaying all historical events.
        """
        # 1. Verify Definition Hash (ADR-C3-09)
        current_hash = version.generate_definition_hash()
        if current_hash != instance.workflow_definition_hash:
            raise RuntimeError("Replay Failed: Workflow definition hash mismatch. Forensic integrity broken.")
            
        nodes_by_id = {n["id"]: n for n in version.nodes}
        
        # 2. Reset transient state to PENDING before replay
        instance.status = InstanceState.PENDING
        instance.context = {}
        
        # We'd also keep track of node executions being rebuilt
        reconstructed_executions = {}
        
        # 3. Apply events chronologically
        sorted_events = sorted(events, key=lambda e: e.sequence)
        
        for event in sorted_events:
            # Rebuild hashes and verify determinism if needed
            # (In a true forensic audit, we'd hash the payload and verify it against DB)
            
            if event.node_execution_id:
                if event.node_execution_id not in reconstructed_executions:
                    node_id = event.payload.get("node_id") # Assume we have this in some event
                    if not node_id:
                        node_id = "unknown" # Fallback, should be in NODE_READY/STARTED
                        
                    reconstructed_executions[event.node_execution_id] = {
                        "status": NodeExecutionState.PENDING,
                        "node_id": node_id
                    }
                    
                execution_state = reconstructed_executions[event.node_execution_id]
                
                # Apply node state transitions purely in memory
                if event.event_type == WorkflowEventType.NODE_STARTED:
                    execution_state["status"] = NodeExecutionState.EXECUTING
                elif event.event_type == WorkflowEventType.NODE_COMPLETED:
                    execution_state["status"] = NodeExecutionState.COMPLETED
                elif event.event_type == WorkflowEventType.NODE_FAILED:
                    execution_state["status"] = NodeExecutionState.FAILED
                    
                # Handle specific rules for crash recovery analysis
                if event.event_type == WorkflowEventType.NODE_COMPLETED:
                    node_def = nodes_by_id.get(execution_state["node_id"])
                    if node_def:
                        mode = NodeType(node_def["type"]).mode
                        if mode == NodeExecutionMode.EFFECTFUL:
                            # Replay logic: Effectful node is COMPLETED. DO NOT RE-EXECUTE.
                            pass 
            
            # Apply instance state transitions
            WorkflowStateMachine.apply_instance_transition(instance, event)
            
        # 4. Analyze final reconstructed state for Recovery needs
        for exec_id, exec_state in reconstructed_executions.items():
            node_def = nodes_by_id.get(exec_state["node_id"])
            if node_def:
                mode = NodeType(node_def["type"]).mode
                
                if exec_state["status"] == NodeExecutionState.EXECUTING and mode == NodeExecutionMode.EFFECTFUL:
                    # KAIROS crashed while waiting for Google Drive to respond
                    raise RuntimeError(f"RECOVERY REQUIRED: Node {exec_id} is Effectful and stuck in EXECUTING.")
                    
                if exec_state["status"] == NodeExecutionState.WAITING and mode == NodeExecutionMode.CONTROL:
                    # KAIROS crashed while waiting. Replay leaves it waiting.
                    instance.status = InstanceState.WAITING
                    
        return instance
