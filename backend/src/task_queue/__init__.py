"""
Task Queue System for Claims Management
========================================

A thread-safe, scalable task queue architecture for handling concurrent claims submissions.

Components:
- ClaimTask: Data model representing a claim to be processed
- ServiceQueue: Thread-safe queue for a specific service department
- Operator: Worker thread that processes claims from a queue
- ServicePool: Pool of operators for a specific service
- Coordinator: Central orchestrator that routes claims to appropriate service queues
- Simulation: Test harness for validating concurrent behavior
"""

from .models import ClaimTask, ClaimStatus, ServiceType
from .service_queue import ServiceQueue
from .operator import Operator
from .service_pool import ServicePool
from .coordinator import Coordinator
from .simulation import ClaimSimulator, VirtualClaimant

__all__ = [
    "ClaimTask",
    "ClaimStatus", 
    "ServiceType",
    "ServiceQueue",
    "Operator",
    "ServicePool",
    "Coordinator",
    "ClaimSimulator",
    "VirtualClaimant",
]
