"""
Data Models for Task Queue System
==================================

Defines the core data structures for claims processing.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class ServiceType(Enum):
    """Types of services that can handle claims."""
    HSE = "HSE"              # Health, Safety, Environment
    IT = "IT"                # Information Technology
    MAINTENANCE = "Maintenance"
    QUALITE = "Qualité"
    LOGISTIQUE = "Logistique"
    SAV = "SAV"              # Service Après-Vente
    CLASSIFICATION = "Classification"


class ClaimStatus(Enum):
    """Status of a claim in the processing pipeline."""
    PENDING = "pending"           # Waiting in queue
    PROCESSING = "processing"     # Being handled by an operator
    COMPLETED = "completed"       # Successfully processed
    FAILED = "failed"            # Processing failed


class ClaimPriority(Enum):
    """Priority levels for claims."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass
class ClaimTask:
    """
    Represents a claim task to be processed.
    
    Attributes:
        claim_id: Unique identifier for the claim
        title: Short description of the claim
        description: Detailed description
        service: Target service department
        priority: Processing priority
        claimant_id: ID of the person who submitted the claim
        status: Current processing status
        created_at: Timestamp when claim was created
        started_at: Timestamp when processing started
        completed_at: Timestamp when processing completed
        operator_id: ID of the operator who processed the claim
        result: Processing result or error message
    """
    title: str
    description: str
    service: ServiceType
    claimant_id: str
    priority: ClaimPriority = ClaimPriority.NORMAL
    claim_id: str = field(default_factory=lambda: f"CLM-{uuid.uuid4().hex[:8].upper()}")
    status: ClaimStatus = ClaimStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    operator_id: Optional[str] = None
    result: Optional[str] = None
    
    def start_processing(self, operator_id: str) -> None:
        """Mark claim as being processed."""
        self.status = ClaimStatus.PROCESSING
        self.started_at = datetime.now()
        self.operator_id = operator_id
    
    def complete(self, result: str) -> None:
        """Mark claim as successfully completed."""
        self.status = ClaimStatus.COMPLETED
        self.completed_at = datetime.now()
        self.result = result
    
    def fail(self, error: str) -> None:
        """Mark claim as failed."""
        self.status = ClaimStatus.FAILED
        self.completed_at = datetime.now()
        self.result = f"ERROR: {error}"
    
    @property
    def processing_time_ms(self) -> Optional[float]:
        """Calculate processing time in milliseconds."""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            return delta.total_seconds() * 1000
        return None
    
    @property
    def queue_time_ms(self) -> Optional[float]:
        """Calculate time spent waiting in queue in milliseconds."""
        if self.started_at:
            delta = self.started_at - self.created_at
            return delta.total_seconds() * 1000
        return None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "claim_id": self.claim_id,
            "title": self.title,
            "description": self.description,
            "service": self.service.value,
            "priority": self.priority.name,
            "claimant_id": self.claimant_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "operator_id": self.operator_id,
            "result": self.result,
            "processing_time_ms": self.processing_time_ms,
            "queue_time_ms": self.queue_time_ms,
        }
    
    def __repr__(self) -> str:
        return f"ClaimTask({self.claim_id}, service={self.service.value}, status={self.status.value})"
