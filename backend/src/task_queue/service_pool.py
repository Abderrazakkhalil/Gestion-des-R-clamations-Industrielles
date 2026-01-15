"""
Service Pool (Thread Pool)
==========================

Implements a fixed-size pool of operator threads for a service.
Uses native thread pool distribution (no manual round-robin).
"""

import threading
import logging
from typing import List, Optional, Callable
from datetime import datetime

from .models import ClaimTask
from .service_queue import ServiceQueue
from .operator import Operator

logger = logging.getLogger(__name__)


class ServicePool:
    """
    Pool of operator threads for a specific service.
    
    The pool:
    - Manages a fixed number of operator threads
    - Uses a shared queue for natural work distribution
    - Provides graceful startup/shutdown
    - Tracks pool-wide statistics
    
    Work Distribution:
    The distribution is handled natively by the queue's blocking get():
    whichever operator becomes available first will take the next claim.
    This is more efficient than manual round-robin.
    
    Attributes:
        service_name: Name of the service
        pool_size: Number of operators in the pool
        queue: The shared service queue
    """
    
    def __init__(
        self,
        service_name: str,
        pool_size: int = 4,
        queue_max_size: int = 0,
        processing_time_range: tuple = (0.5, 2.0),
        on_claim_processed: Optional[Callable[[ClaimTask, str], None]] = None
    ):
        """
        Initialize the service pool.
        
        Args:
            service_name: Identifier for the service
            pool_size: Number of operator threads
            queue_max_size: Maximum queue capacity (0 = unlimited)
            processing_time_range: (min, max) seconds for processing
            on_claim_processed: Callback when claims are processed
        """
        self.service_name = service_name
        self.pool_size = pool_size
        self.processing_time_range = processing_time_range
        self.on_claim_processed = on_claim_processed
        
        # Create shared queue for all operators
        self.queue = ServiceQueue(service_name, max_size=queue_max_size)
        
        # Create operators
        self.operators: List[Operator] = []
        for i in range(pool_size):
            operator_id = f"{service_name}-OP{i+1:02d}"
            operator = Operator(
                service_queue=self.queue,
                operator_id=operator_id,
                processing_time_range=processing_time_range,
                on_claim_processed=on_claim_processed
            )
            self.operators.append(operator)
        
        self._started = False
        self._started_at: Optional[datetime] = None
        
        logger.info(
            f"[{service_name}] Service pool created with {pool_size} operators"
        )
    
    def start(self) -> None:
        """Start all operators in the pool."""
        if self._started:
            logger.warning(f"[{self.service_name}] Pool already started")
            return
        
        logger.info(f"[{self.service_name}] Starting {self.pool_size} operators...")
        self._started_at = datetime.now()
        
        for operator in self.operators:
            operator.start()
        
        self._started = True
        logger.info(f"[{self.service_name}] All operators started")
    
    def stop(self, wait: bool = True, timeout: Optional[float] = None) -> None:
        """
        Stop all operators in the pool.
        
        Args:
            wait: Whether to wait for operators to finish
            timeout: Maximum time to wait for each operator
        """
        logger.info(f"[{self.service_name}] Stopping pool...")
        
        # Signal all operators to stop
        for operator in self.operators:
            operator.stop()
        
        # Wait for operators to finish
        if wait:
            for operator in self.operators:
                operator.join(timeout=timeout)
                if operator.is_alive():
                    logger.warning(
                        f"[{self.service_name}] Operator {operator.operator_id} "
                        f"did not stop within timeout"
                    )
        
        self._started = False
        logger.info(f"[{self.service_name}] Pool stopped")
    
    def submit(self, claim: ClaimTask) -> bool:
        """
        Submit a claim to the pool's queue.
        
        Args:
            claim: The claim to process
            
        Returns:
            True if claim was queued, False if queue is full
        """
        return self.queue.put(claim, block=False)
    
    def wait_completion(self) -> None:
        """Block until all queued claims are processed."""
        self.queue.join()
    
    @property
    def is_running(self) -> bool:
        """Check if pool is running."""
        return self._started
    
    @property
    def active_operators(self) -> int:
        """Number of operators currently processing claims."""
        return sum(1 for op in self.operators if op.is_busy)
    
    @property
    def idle_operators(self) -> int:
        """Number of operators waiting for claims."""
        return sum(1 for op in self.operators if not op.is_busy)
    
    @property
    def pending_claims(self) -> int:
        """Number of claims waiting in queue."""
        return self.queue.pending_count
    
    @property
    def total_processed(self) -> int:
        """Total claims processed by all operators."""
        return sum(op.claims_processed for op in self.operators)
    
    def get_statistics(self) -> dict:
        """Get pool-wide statistics."""
        operator_stats = [op.get_statistics() for op in self.operators]
        queue_stats = self.queue.get_statistics()
        
        # Calculate load distribution
        claims_per_operator = [op.claims_processed for op in self.operators]
        max_claims = max(claims_per_operator) if claims_per_operator else 0
        min_claims = min(claims_per_operator) if claims_per_operator else 0
        
        # Load balance score (1.0 = perfect balance, 0.0 = all work on one thread)
        if max_claims > 0:
            balance_score = min_claims / max_claims
        else:
            balance_score = 1.0
        
        uptime = 0.0
        if self._started_at:
            uptime = (datetime.now() - self._started_at).total_seconds()
        
        return {
            "service": self.service_name,
            "pool_size": self.pool_size,
            "is_running": self._started,
            "uptime_seconds": round(uptime, 2),
            "active_operators": self.active_operators,
            "idle_operators": self.idle_operators,
            "total_processed": self.total_processed,
            "pending_claims": self.pending_claims,
            "load_balance_score": round(balance_score, 2),
            "queue": queue_stats,
            "operators": operator_stats,
        }
    
    def get_operator_workload(self) -> dict:
        """Get claims processed per operator."""
        return {
            op.operator_id: op.claims_processed
            for op in self.operators
        }
    
    def __repr__(self) -> str:
        return (
            f"ServicePool({self.service_name}, operators={self.pool_size}, "
            f"active={self.active_operators}, pending={self.pending_claims})"
        )
