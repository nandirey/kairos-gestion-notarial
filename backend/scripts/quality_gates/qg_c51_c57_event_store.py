import os
import sys
import unittest
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from backend.app.workflow.domain.events import WorkflowEvent, WorkflowEventType, ConcurrencyException
from backend.app.workflow.infrastructure.repositories.postgres_event_store import PostgresEventStore, Base, EventRecord, AggregateVersionRecord
from backend.app.workflow.services.event_validator import EventStreamValidator, EventTamperedException

class TestEventStoreOCCAndIntegrity(unittest.TestCase):
    postgres = None

    @classmethod
    def setUpClass(cls):
        cls.postgres = PostgresContainer("postgres:15-alpine")
        cls.postgres.start()
        cls.engine = create_engine(cls.postgres.get_connection_url(), poolclass=NullPool)
        Base.metadata.create_all(cls.engine)
        cls.SessionFactory = sessionmaker(bind=cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.postgres.stop()

    def setUp(self):
        # Clear tables before each test
        with self.SessionFactory() as session:
            session.execute(EventRecord.__table__.delete())
            session.execute(AggregateVersionRecord.__table__.delete())
            session.commit()
            
        self.event_store = PostgresEventStore(self.SessionFactory)
        self.instance_id = f"test-instance-{datetime.now().timestamp()}"

    def create_event(self, sequence: int, previous_hash: str = None) -> WorkflowEvent:
        return WorkflowEvent.create(
            event_id=f"evt-{sequence}",
            workflow_instance_id=self.instance_id,
            sequence=sequence,
            event_type=WorkflowEventType.NODE_COMPLETED,
            payload={"data": f"step-{sequence}"},
            previous_event_hash=previous_hash,
            created_at=datetime.now(timezone.utc).isoformat()
        )

    def test_qg_c54_atomic_append_and_c53_read_consistency(self):
        """QG-C54 & QG-C53: Validates atomic appends and sequential reads."""
        prev_hash = None
        for i in range(1, 101):
            evt = self.create_event(i, prev_hash)
            self.event_store.append(evt, expected_version=i-1)
            prev_hash = evt.event_hash
            
        stream = self.event_store.get_stream(self.instance_id)
        self.assertEqual(len(stream), 100)
        self.assertEqual(stream[0].sequence, 1)
        self.assertEqual(stream[-1].sequence, 100)
        
        # Test integrity validator
        EventStreamValidator.validate_stream(stream)

    def test_qg_c55_atomic_rollback(self):
        """QG-C55: Validates atomicity and rollback behavior."""
        evt1 = self.create_event(1)
        self.event_store.append(evt1, expected_version=0)
        
        evt2 = self.create_event(2, evt1.event_hash)
        
        # We simulate a failure in the append logic to ensure the transaction rolls back.
        # We can simulate this by causing a sequence mismatch which raises ValueError.
        evt2_bad_seq = self.create_event(5, evt1.event_hash)
        
        with self.assertRaises(ValueError):
            self.event_store.append(evt2_bad_seq, expected_version=1)
            
        # Verify event does not exist, version unchanged, hash chain unchanged
        stream = self.event_store.get_stream(self.instance_id)
        self.assertEqual(len(stream), 1)
        self.assertEqual(stream[-1].sequence, 1)
        
        version = self.event_store.get_version(self.instance_id)
        self.assertEqual(version, 1)

    def test_qg_c51_occ_race_condition_protection(self):
        """QG-C51: Ensures OCC rejects stale expected_versions."""
        evt1 = self.create_event(1)
        self.event_store.append(evt1, expected_version=0)
        
        evt2_a = self.create_event(2, evt1.event_hash)
        evt2_b = self.create_event(2, evt1.event_hash)
        evt2_b.event_id = "evt-2-alternate"
        
        # Write A works
        self.event_store.append(evt2_a, expected_version=1)
        
        # Write B fails due to OCC
        with self.assertRaises(ConcurrencyException):
            self.event_store.append(evt2_b, expected_version=1)
            
    def test_qg_c56_concurrent_multi_worker(self):
        """QG-C56: Concurrent writes attempt to append the same expected_version."""
        evt1 = self.create_event(1)
        self.event_store.append(evt1, expected_version=0)
        
        evt2 = self.create_event(2, evt1.event_hash)
        self.event_store.append(evt2, expected_version=1)
        
        # Now we have version = 2
        # We try to append sequence 3 concurrently from multiple workers using expected_version = 2
        def worker_append(worker_id):
            evt3 = self.create_event(3, evt2.event_hash)
            evt3.event_id = f"evt-3-{worker_id}"
            try:
                self.event_store.append(evt3, expected_version=2)
                return f"COMMITTED sequence=3"
            except ConcurrencyException as ce:
                return f"OCC_CONFLICT expected=2 actual=3"
            except Exception as e:
                return f"ERROR: {str(e)}"
                
        num_workers = 10
        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            results = list(executor.map(worker_append, range(num_workers)))
            
        successes = [r for r in results if r == "COMMITTED sequence=3"]
        conflicts = [r for r in results if r == "OCC_CONFLICT expected=2 actual=3"]
        
        # Assert Exactly ONE winner and N-1 OCC conflicts
        self.assertEqual(len(successes), 1)
        self.assertEqual(len(conflicts), num_workers - 1)
        
        # Ensure replay is valid
        stream = self.event_store.get_stream(self.instance_id)
        self.assertEqual(len(stream), 3)
        self.assertEqual(stream[-1].sequence, 3)
        EventStreamValidator.validate_stream(stream)

    def test_qg_c57_event_tampering_detection(self):
        """QG-C57: Replay/Integrity Validator rejects tampered streams."""
        evt1 = self.create_event(1)
        self.event_store.append(evt1, expected_version=0)
        
        evt2 = self.create_event(2, evt1.event_hash)
        self.event_store.append(evt2, expected_version=1)
        
        # Tamper with the database directly
        with self.SessionFactory() as session:
            record = session.query(EventRecord).filter_by(workflow_instance_id=self.instance_id, sequence=2).first()
            record.payload = {"data": "hacked"}
            session.commit()
            
        stream = self.event_store.get_stream(self.instance_id)
        
        with self.assertRaises(EventTamperedException):
            EventStreamValidator.validate_stream(stream)

if __name__ == '__main__':
    unittest.main()
