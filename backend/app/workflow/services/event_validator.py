import hashlib
import json
from typing import List
from backend.app.workflow.domain.events import WorkflowEvent

class EventTamperedException(Exception):
    """Raised when an event stream has been maliciously or accidentally modified."""
    pass

class EventStreamValidator:
    """
    Forensic validator for Workflow Event Streams.
    Ensures that the stream is mathematically continuous and untampered.
    """
    
    @staticmethod
    def validate_stream(events: List[WorkflowEvent]) -> None:
        """
        Validates the dual-dimensional integrity of an event stream.
        Raises EventTamperedException if any anomaly is found.
        """
        if not events:
            return
            
        previous_hash = None
        expected_sequence = 1
        
        for event in events:
            # 1. Validate sequence monotonicity (no gaps, starts at 1)
            if event.sequence != expected_sequence:
                raise EventTamperedException(f"Sequence gap detected: Expected {expected_sequence}, got {event.sequence}")
            
            # 2. Validate aggregate_version equals sequence
            if event.aggregate_version != event.sequence:
                raise EventTamperedException(f"Sequence mismatch: aggregate_version {event.aggregate_version} != sequence {event.sequence}")
                
            # 3. Validate previous_event_hash linkage
            if event.previous_event_hash != previous_hash:
                raise EventTamperedException(f"Broken hash chain at sequence {event.sequence}: Expected {previous_hash}, got {event.previous_event_hash}")
                
            # 4. Validate payload_hash internally
            recomputed_payload_hash = f"pl:{hashlib.sha256(json.dumps(event.payload, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()}"
            if event.payload_hash != recomputed_payload_hash:
                raise EventTamperedException(f"Payload tampered at sequence {event.sequence}: Hash mismatch")
                
            # 5. Validate event_hash (Dual-Dimension wrap)
            event_data = f"{event.payload_hash}:{event.previous_event_hash or 'NONE'}:{event.sequence}:{event.event_type.value}:{event.workflow_instance_id}"
            recomputed_event_hash = f"wevt:{hashlib.sha256(event_data.encode('utf-8')).hexdigest()}"
            
            if event.event_hash != recomputed_event_hash:
                print(f"STORED EVENT HASH: {event.event_hash}")
                print(f"RECOMPUTED EVENT HASH: {recomputed_event_hash}")
                print(f"STORED EVENT DATA THAT WAS USED (probably): {event.payload_hash}:{event.previous_event_hash or 'NONE'}:{event.sequence}:{event.event_type.value}:{event.workflow_instance_id}")
                raise EventTamperedException(f"Event tampered at sequence {event.sequence}: Hash mismatch")
                
            previous_hash = event.event_hash
            expected_sequence += 1
