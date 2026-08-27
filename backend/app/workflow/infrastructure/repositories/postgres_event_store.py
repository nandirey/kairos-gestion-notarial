import json
from typing import List, Optional
from sqlalchemy import Column, Integer, String, JSON, UniqueConstraint, text
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.exc import IntegrityError
from backend.app.workflow.domain.events import WorkflowEvent, WorkflowEventType, EventStore, ConcurrencyException

Base = declarative_base()

class EventRecord(Base):
    __tablename__ = "workflow_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, unique=True, nullable=False)
    workflow_instance_id = Column(String, nullable=False, index=True)
    sequence = Column(Integer, nullable=False)
    aggregate_version = Column(Integer, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    payload_hash = Column(String, nullable=False)
    previous_event_hash = Column(String, nullable=True)
    event_hash = Column(String, nullable=False)
    created_at = Column(String, nullable=False)
    
    __table_args__ = (
        UniqueConstraint('workflow_instance_id', 'sequence', name='uq_workflow_instance_sequence'),
    )

class AggregateVersionRecord(Base):
    __tablename__ = "workflow_aggregate_versions"
    workflow_instance_id = Column(String, primary_key=True)
    current_version = Column(Integer, nullable=False, default=0)

class PostgresEventStore(EventStore):
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def append(self, event: WorkflowEvent, expected_version: int) -> None:
        with self.session_factory() as session:
            try:
                # 1. Lock the aggregate version row (Pessimistic lock for atomic OCC update)
                version_record = session.query(AggregateVersionRecord).filter_by(
                    workflow_instance_id=event.workflow_instance_id
                ).with_for_update().first()
                
                current_version = version_record.current_version if version_record else 0
                    
                # 2. Compare with expected_version (OCC check)
                if current_version != expected_version:
                    session.rollback()
                    raise ConcurrencyException(
                        f"OCC Failed: Expected version {expected_version}, but actual is {current_version}"
                    )
                
                # 3. Validate sequentiality (sequence must be exactly expected_version + 1)
                if event.sequence != expected_version + 1:
                    session.rollback()
                    raise ValueError(f"Sequence {event.sequence} does not sequentially follow {expected_version}")
                
                # 4. Append event
                record = EventRecord(
                    event_id=event.event_id,
                    workflow_instance_id=event.workflow_instance_id,
                    sequence=event.sequence,
                    aggregate_version=event.aggregate_version,
                    event_type=event.event_type.value,
                    payload=event.payload,
                    payload_hash=event.payload_hash,
                    previous_event_hash=event.previous_event_hash,
                    event_hash=event.event_hash,
                    created_at=event.created_at
                )
                session.add(record)
                
                # 5. Update or insert aggregate version projection
                if version_record is None:
                    version_record = AggregateVersionRecord(
                        workflow_instance_id=event.workflow_instance_id,
                        current_version=event.sequence
                    )
                    session.add(version_record)
                else:
                    version_record.current_version = event.sequence
                    
                # 6. Commit
                session.commit()
            except IntegrityError as e:
                session.rollback()
                raise ConcurrencyException("OCC Failed: UNIQUE constraint on instance_id and sequence violated") from e
            except Exception as e:
                session.rollback()
                raise e

    def get_stream(self, instance_id: str) -> list[WorkflowEvent]:
        with self.session_factory() as session:
            records = session.query(EventRecord).filter_by(
                workflow_instance_id=instance_id
            ).order_by(EventRecord.sequence.asc()).all()
            
            return [
                WorkflowEvent(
                    event_id=r.event_id,
                    workflow_instance_id=r.workflow_instance_id,
                    sequence=r.sequence,
                    aggregate_version=r.aggregate_version,
                    event_type=WorkflowEventType(r.event_type),
                    payload=r.payload,
                    payload_hash=r.payload_hash,
                    previous_event_hash=r.previous_event_hash,
                    event_hash=r.event_hash,
                    created_at=r.created_at
                )
                for r in records
            ]

    def get_version(self, instance_id: str) -> int:
        with self.session_factory() as session:
            version_record = session.query(AggregateVersionRecord).filter_by(
                workflow_instance_id=instance_id
            ).first()
            return version_record.current_version if version_record else 0
