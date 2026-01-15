"""
Central Coordinator
===================

The main orchestrator that routes claims to appropriate service queues.
Receives claims and distributes them based on service type.
"""

import threading
import logging
from typing import Dict, Optional, Callable, List
from datetime import datetime
from collections import defaultdict

from .models import ClaimTask, ClaimStatus, ServiceType
from .service_pool import ServicePool

logger = logging.getLogger(__name__)


class Coordinator:
    """
    Central coordinator for the claims management system.
    
    Responsibilities:
    - Receive claims from claimants (real or virtual)
    - Route claims to the appropriate service queue
    - Track global system state and statistics
    - Provide graceful startup/shutdown for all services
    
    Attributes:
        service_pools: Dictionary mapping ServiceType to ServicePool
    """
    
    def __init__(
        self,
        default_pool_size: int = 4,
        service_pool_sizes: Optional[Dict[ServiceType, int]] = None,
        processing_time_range: tuple = (0.5, 2.0),
    ):
        """
        Initialize the coordinator.
        
        Args:
            default_pool_size: Default number of operators per service
            service_pool_sizes: Custom pool sizes per service
            processing_time_range: (min, max) processing time in seconds
        """
        self.default_pool_size = default_pool_size
        self.processing_time_range = processing_time_range
        
        # Merge default with custom sizes
        self.pool_sizes = {st: default_pool_size for st in ServiceType}
        if service_pool_sizes:
            self.pool_sizes.update(service_pool_sizes)
        
        # Create service pools
        self.service_pools: Dict[ServiceType, ServicePool] = {}
        for service_type in ServiceType:
            pool_size = self.pool_sizes[service_type]
            self.service_pools[service_type] = ServicePool(
                service_name=service_type.value,
                pool_size=pool_size,
                processing_time_range=processing_time_range,
                on_claim_processed=self._on_claim_processed
            )
        
        # Global tracking
        self._lock = threading.Lock()
        self._all_claims: List[ClaimTask] = []
        self._claims_by_service: Dict[ServiceType, List[ClaimTask]] = defaultdict(list)
        self._claims_by_status: Dict[ClaimStatus, List[ClaimTask]] = defaultdict(list)
        self._event_log: List[dict] = []
        
        self._started = False
        self._started_at: Optional[datetime] = None
        
        logger.info(
            f"Coordinator initialized with {len(ServiceType)} services. "
            f"Pool sizes: {dict((st.value, self.pool_sizes[st]) for st in ServiceType)}"
        )
    
    def start(self) -> None:
        """Start all service pools."""
        if self._started:
            logger.warning("Coordinator already started")
            return
        
        logger.info("=" * 60)
        logger.info("COORDINATOR: Starting all service pools...")
        logger.info("=" * 60)
        
        self._started_at = datetime.now()
        
        for service_type, pool in self.service_pools.items():
            pool.start()
        
        self._started = True
        self._log_event("SYSTEM", "Coordinator started")
        
        logger.info("=" * 60)
        logger.info("COORDINATOR: All services ready")
        logger.info("=" * 60)
    
    def stop(self, wait: bool = True, timeout: Optional[float] = 5.0) -> None:
        """
        Stop all service pools.
        
        Args:
            wait: Whether to wait for all claims to be processed
            timeout: Timeout for waiting
        """
        logger.info("=" * 60)
        logger.info("COORDINATOR: Shutting down...")
        logger.info("=" * 60)
        
        for service_type, pool in self.service_pools.items():
            pool.stop(wait=wait, timeout=timeout)
        
        self._started = False
        self._log_event("SYSTEM", "Coordinator stopped")
        
        logger.info("=" * 60)
        logger.info("COORDINATOR: Shutdown complete")
        logger.info("=" * 60)
    
    def submit_claim(self, claim: ClaimTask) -> bool:
        """
        Submit a claim for processing.
        
        The claim is routed to the appropriate service queue
        based on its service type.
        
        Args:
            claim: The claim to submit
            
        Returns:
            True if claim was accepted, False otherwise
        """
        if not self._started:
            logger.error("Cannot submit claim: Coordinator not started")
            return False
        
        # Get the appropriate service pool
        service_pool = self.service_pools.get(claim.service)
        if not service_pool:
            logger.error(f"Unknown service type: {claim.service}")
            return False
        
        # Submit to the pool's queue
        success = service_pool.submit(claim)
        
        if success:
            with self._lock:
                self._all_claims.append(claim)
                self._claims_by_service[claim.service].append(claim)
                self._claims_by_status[claim.status].append(claim)
            
            self._log_event(
                "SUBMISSION",
                f"Claim {claim.claim_id} submitted to {claim.service.value}",
                claim_id=claim.claim_id
            )
        else:
            logger.warning(f"Claim {claim.claim_id} rejected - queue full")
        
        return success
    
    def _on_claim_processed(self, claim: ClaimTask, operator_id: str) -> None:
        """Callback when a claim is processed."""
        self._log_event(
            "PROCESSED",
            f"Claim {claim.claim_id} completed by {operator_id}",
            claim_id=claim.claim_id,
            operator_id=operator_id
        )
    
    def _log_event(self, event_type: str, message: str, **kwargs) -> None:
        """Log a system event."""
        event = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "message": message,
            **kwargs
        }
        with self._lock:
            self._event_log.append(event)
        logger.debug(f"[EVENT] {event_type}: {message}")
    
    def wait_all_complete(self) -> None:
        """Block until all submitted claims are processed."""
        logger.info("Waiting for all claims to be processed...")
        for pool in self.service_pools.values():
            pool.wait_completion()
        logger.info("All claims processed!")
    
    def get_all_claims(self) -> List[ClaimTask]:
        """Get all submitted claims."""
        with self._lock:
            return list(self._all_claims)
    
    def get_claims_by_service(self, service: ServiceType) -> List[ClaimTask]:
        """Get claims for a specific service."""
        with self._lock:
            return list(self._claims_by_service[service])
    
    def get_event_log(self) -> List[dict]:
        """Get the event log."""
        with self._lock:
            return list(self._event_log)
    
    def get_statistics(self) -> dict:
        """Get comprehensive system statistics."""
        pool_stats = {
            service_type.value: pool.get_statistics()
            for service_type, pool in self.service_pools.items()
        }
        
        with self._lock:
            total_submitted = len(self._all_claims)
            total_completed = sum(
                1 for c in self._all_claims 
                if c.status == ClaimStatus.COMPLETED
            )
            total_processing = sum(
                1 for c in self._all_claims 
                if c.status == ClaimStatus.PROCESSING
            )
            total_pending = sum(
                1 for c in self._all_claims 
                if c.status == ClaimStatus.PENDING
            )
        
        uptime = 0.0
        if self._started_at:
            uptime = (datetime.now() - self._started_at).total_seconds()
        
        # Aggregate pool statistics
        total_operators = sum(pool.pool_size for pool in self.service_pools.values())
        active_operators = sum(pool.active_operators for pool in self.service_pools.values())
        
        return {
            "is_running": self._started,
            "uptime_seconds": round(uptime, 2),
            "total_services": len(self.service_pools),
            "total_operators": total_operators,
            "active_operators": active_operators,
            "idle_operators": total_operators - active_operators,
            "claims": {
                "total_submitted": total_submitted,
                "completed": total_completed,
                "processing": total_processing,
                "pending": total_pending,
            },
            "services": pool_stats,
        }
    
    def print_summary(self) -> None:
        """Print a summary of the system state."""
        stats = self.get_statistics()
        
        print("\n" + "=" * 70)
        print("TASK QUEUE SYSTEM - SUMMARY")
        print("=" * 70)
        print(f"Running: {stats['is_running']}")
        print(f"Uptime: {stats['uptime_seconds']:.2f} seconds")
        print(f"Total Services: {stats['total_services']}")
        print(f"Total Operators: {stats['total_operators']}")
        print(f"Active/Idle: {stats['active_operators']}/{stats['idle_operators']}")
        print("-" * 70)
        print("CLAIMS STATUS:")
        print(f"  Submitted: {stats['claims']['total_submitted']}")
        print(f"  Completed: {stats['claims']['completed']}")
        print(f"  Processing: {stats['claims']['processing']}")
        print(f"  Pending: {stats['claims']['pending']}")
        print("-" * 70)
        print("SERVICE POOLS:")
        for service_name, pool_stats in stats['services'].items():
            print(f"\n  [{service_name}]")
            print(f"    Operators: {pool_stats['pool_size']}")
            print(f"    Processed: {pool_stats['total_processed']}")
            print(f"    Pending: {pool_stats['pending_claims']}")
            print(f"    Load Balance: {pool_stats['load_balance_score']:.2f}")
            if pool_stats['operators']:
                workload = {op['operator_id']: op['claims_processed'] 
                           for op in pool_stats['operators']}
                print(f"    Workload: {workload}")
        print("=" * 70 + "\n")
    
    def __repr__(self) -> str:
        return f"Coordinator(services={len(self.service_pools)}, running={self._started})"
