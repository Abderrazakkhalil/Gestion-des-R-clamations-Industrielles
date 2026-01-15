"""
Thread-Safe Service Queue
=========================

Implements a thread-safe queue for a specific service department.
Uses Python's queue.Queue which is inherently thread-safe.
"""

import queue
import threading
import logging
from typing import Optional, List
from datetime import datetime

from .models import ClaimTask, ClaimStatus

logger = logging.getLogger(__name__)


class ServiceQueue:
    """
    Thread-safe queue for claims destined for a specific service.
    
    Features:
    - Thread-safe put/get operations (using queue.Queue)
    - Statistics tracking (submitted, processed, pending)
    - Timeout support for blocking operations
    - Queue state inspection
    
    Attributes:
        service_name: Name of the service this queue serves
        max_size: Maximum queue capacity (0 = unlimited)
    """
    
    def __init__(self, service_name: str, max_size: int = 0):
        """
        Initialize the service queue.
        
        Args:
            service_name: Identifier for the service
            max_size: Maximum queue size (0 for unlimited)
        """
        self.service_name = service_name
        self.max_size = max_size
        self._queue: queue.Queue[ClaimTask] = queue.Queue(maxsize=max_size)
        self._lock = threading.Lock()
        
        # Statistics
        self._total_submitted = 0
        self._total_processed = 0
        self._processed_claims: List[ClaimTask] = []
        
        logger.info(f"[{self.service_name}] Service queue initialized (max_size={max_size})")
    
    def put(self, claim: ClaimTask, block: bool = True, timeout: Optional[float] = None) -> bool:
        """
        Add a claim to the queue.
        
        Args:
            claim: The claim task to add
            block: Whether to block if queue is full
            timeout: Timeout for blocking operation
            
        Returns:
            True if claim was added, False if queue was full
        """
        try:
            self._queue.put(claim, block=block, timeout=timeout)
            with self._lock:
                self._total_submitted += 1
            logger.info(
                f"[{self.service_name}] Claim {claim.claim_id} added to queue "
                f"(queue_size={self._queue.qsize()}, total_submitted={self._total_submitted})"
            )
            return True
        except queue.Full:
            logger.warning(f"[{self.service_name}] Queue full, claim {claim.claim_id} rejected")
            return False
    
    def get(self, block: bool = True, timeout: Optional[float] = None) -> Optional[ClaimTask]:
        """
        Get the next claim from the queue.
        
        Args:
            block: Whether to block if queue is empty
            timeout: Timeout for blocking operation
            
        Returns:
            The next claim, or None if queue is empty/timeout
        """
        try:
            claim = self._queue.get(block=block, timeout=timeout)
            return claim
        except queue.Empty:
            return None
    
    def task_done(self, claim: ClaimTask) -> None:
        """
        Mark a task as completed.
        Called after processing is finished.
        """
        self._queue.task_done()
        with self._lock:
            self._total_processed += 1
            self._processed_claims.append(claim)
        logger.debug(f"[{self.service_name}] Claim {claim.claim_id} marked as done")
    
    def qsize(self) -> int:
        """Get the approximate queue size."""
        return self._queue.qsize()
    
    def empty(self) -> bool:
        """Check if queue is empty."""
        return self._queue.empty()
    
    def full(self) -> bool:
        """Check if queue is full."""
        return self._queue.full()
    
    def join(self) -> None:
        """Block until all tasks in queue are processed."""
        self._queue.join()
    
    @property
    def total_submitted(self) -> int:
        """Total number of claims submitted to this queue."""
        with self._lock:
            return self._total_submitted
    
    @property
    def total_processed(self) -> int:
        """Total number of claims processed from this queue."""
        with self._lock:
            return self._total_processed
    
    @property
    def pending_count(self) -> int:
        """Number of claims waiting in queue."""
        return self._queue.qsize()
    
    def get_processed_claims(self) -> List[ClaimTask]:
        """Get list of all processed claims."""
        with self._lock:
            return list(self._processed_claims)
    
    def get_statistics(self) -> dict:
        """Get queue statistics."""
        with self._lock:
            avg_processing_time = 0.0
            avg_queue_time = 0.0
            
            if self._processed_claims:
                processing_times = [
                    c.processing_time_ms for c in self._processed_claims 
                    if c.processing_time_ms is not None
                ]
                queue_times = [
                    c.queue_time_ms for c in self._processed_claims 
                    if c.queue_time_ms is not None
                ]
                
                if processing_times:
                    avg_processing_time = sum(processing_times) / len(processing_times)
                if queue_times:
                    avg_queue_time = sum(queue_times) / len(queue_times)
            
            return {
                "service": self.service_name,
                "total_submitted": self._total_submitted,
                "total_processed": self._total_processed,
                "pending": self._queue.qsize(),
                "avg_processing_time_ms": round(avg_processing_time, 2),
                "avg_queue_time_ms": round(avg_queue_time, 2),
            }
    
    def __repr__(self) -> str:
        return f"ServiceQueue({self.service_name}, pending={self.pending_count})"
