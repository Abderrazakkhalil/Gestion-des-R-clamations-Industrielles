"""
Operator (Worker Thread)
========================

Implements a worker thread that processes claims from a service queue.
Each operator can only process one claim at a time.
"""

import threading
import logging
import random
import time
from typing import Optional, Callable
from datetime import datetime

from .models import ClaimTask, ClaimStatus
from .service_queue import ServiceQueue

logger = logging.getLogger(__name__)


class Operator(threading.Thread):
    """
    Worker thread that processes claims from a service queue.
    
    Each operator:
    - Processes one claim at a time (thread-safety guaranteed)
    - Blocks waiting for claims when queue is empty
    - Can be gracefully stopped via stop() method
    - Tracks processing statistics
    
    Attributes:
        operator_id: Unique identifier for this operator
        service_queue: The queue this operator pulls claims from
        is_busy: Whether operator is currently processing a claim
    """
    
    # Class-level counter for unique IDs
    _id_counter = 0
    _id_lock = threading.Lock()
    
    def __init__(
        self,
        service_queue: ServiceQueue,
        operator_id: Optional[str] = None,
        processing_time_range: tuple = (0.5, 2.0),
        on_claim_processed: Optional[Callable[[ClaimTask, str], None]] = None
    ):
        """
        Initialize the operator.
        
        Args:
            service_queue: Queue to pull claims from
            operator_id: Optional custom ID (auto-generated if not provided)
            processing_time_range: (min, max) seconds for simulated processing
            on_claim_processed: Callback when a claim is processed
        """
        # Generate unique ID if not provided
        if operator_id is None:
            with Operator._id_lock:
                Operator._id_counter += 1
                operator_id = f"OP-{Operator._id_counter:03d}"
        
        super().__init__(name=f"Operator-{operator_id}", daemon=True)
        
        self.operator_id = operator_id
        self.service_queue = service_queue
        self.processing_time_range = processing_time_range
        self.on_claim_processed = on_claim_processed
        
        self._stop_event = threading.Event()
        self._is_busy = False
        self._busy_lock = threading.Lock()
        self._current_claim: Optional[ClaimTask] = None
        
        # Statistics
        self._claims_processed = 0
        self._total_processing_time = 0.0
        self._started_at: Optional[datetime] = None
        
        logger.info(
            f"[{self.operator_id}] Operator initialized for service "
            f"'{service_queue.service_name}'"
        )
    
    def run(self) -> None:
        """Main operator loop - continuously process claims from queue."""
        self._started_at = datetime.now()
        logger.info(f"[{self.operator_id}] Started processing claims")
        
        while not self._stop_event.is_set():
            try:
                # Block waiting for a claim (with timeout to check stop event)
                claim = self.service_queue.get(block=True, timeout=0.5)
                
                if claim is None:
                    continue
                
                # Process the claim
                self._process_claim(claim)
                
            except Exception as e:
                logger.error(f"[{self.operator_id}] Error in processing loop: {e}")
                time.sleep(0.1)
        
        logger.info(
            f"[{self.operator_id}] Stopped. Total claims processed: {self._claims_processed}"
        )
    
    def _process_claim(self, claim: ClaimTask) -> None:
        """
        Process a single claim.
        
        Args:
            claim: The claim to process
        """
        # Mark as busy
        with self._busy_lock:
            self._is_busy = True
            self._current_claim = claim
        
        try:
            # Mark claim as processing
            claim.start_processing(self.operator_id)
            
            logger.info(
                f"[{self.operator_id}] Started processing claim {claim.claim_id} "
                f"(service={claim.service.value}, priority={claim.priority.name})"
            )
            
            # Simulate processing time
            processing_time = random.uniform(*self.processing_time_range)
            time.sleep(processing_time)
            
            # Complete the claim
            result = self._generate_result(claim)
            claim.complete(result)
            
            # Update statistics
            self._claims_processed += 1
            self._total_processing_time += processing_time
            
            # Notify queue that task is done
            self.service_queue.task_done(claim)
            
            logger.info(
                f"[{self.operator_id}] Completed claim {claim.claim_id} "
                f"(processing_time={claim.processing_time_ms:.0f}ms)"
            )
            
            # Callback if registered
            if self.on_claim_processed:
                self.on_claim_processed(claim, self.operator_id)
                
        except Exception as e:
            claim.fail(str(e))
            self.service_queue.task_done(claim)
            logger.error(f"[{self.operator_id}] Failed to process claim {claim.claim_id}: {e}")
            
        finally:
            # Mark as not busy
            with self._busy_lock:
                self._is_busy = False
                self._current_claim = None
    
    def _generate_result(self, claim: ClaimTask) -> str:
        """Generate a processing result for the claim."""
        return (
            f"Claim '{claim.title}' processed successfully by {self.operator_id}. "
            f"Service: {claim.service.value}. Resolution: Standard procedure applied."
        )
    
    def stop(self) -> None:
        """Signal the operator to stop after current claim."""
        logger.info(f"[{self.operator_id}] Stop requested")
        self._stop_event.set()
    
    @property
    def is_busy(self) -> bool:
        """Check if operator is currently processing a claim."""
        with self._busy_lock:
            return self._is_busy
    
    @property
    def current_claim(self) -> Optional[ClaimTask]:
        """Get the claim currently being processed."""
        with self._busy_lock:
            return self._current_claim
    
    @property
    def claims_processed(self) -> int:
        """Number of claims processed by this operator."""
        return self._claims_processed
    
    def get_statistics(self) -> dict:
        """Get operator statistics."""
        avg_time = 0.0
        if self._claims_processed > 0:
            avg_time = (self._total_processing_time / self._claims_processed) * 1000
        
        uptime = 0.0
        if self._started_at:
            uptime = (datetime.now() - self._started_at).total_seconds()
        
        return {
            "operator_id": self.operator_id,
            "service": self.service_queue.service_name,
            "is_busy": self.is_busy,
            "claims_processed": self._claims_processed,
            "avg_processing_time_ms": round(avg_time, 2),
            "uptime_seconds": round(uptime, 2),
            "is_running": self.is_alive() and not self._stop_event.is_set(),
        }
    
    def __repr__(self) -> str:
        status = "busy" if self.is_busy else "idle"
        return f"Operator({self.operator_id}, {status}, processed={self._claims_processed})"
