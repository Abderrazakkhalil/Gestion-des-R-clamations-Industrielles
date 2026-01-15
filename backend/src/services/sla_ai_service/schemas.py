"""
SLA Decision Schemas
====================

Pydantic models for validated SLA decisions with strict JSON schema validation.
"""

from typing import List, Optional
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class SLACriticality(str, Enum):
    """SLA criticality levels."""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class SLARisk(str, Enum):
    """SLA breach risk levels."""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TodoStatus(str, Enum):
    """Status of a todo item."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TodoItem(BaseModel):
    """
    Single task item in the operator's to-do list.
    
    NOTE: Tasks do NOT have individual timers. Only the global SLA delay applies.
    
    Attributes:
        task: Description of the task to perform
        priority: Task priority (1 = highest)
        step_number: Sequential step number for ordered execution
        verification: How to verify this step is complete
        dependencies: List of step numbers that must be completed first
        status: Current status of the task
    """
    task: str = Field(..., description="Task description")
    # NOTE: deadline_minutes removed - SLA uses single global timer only
    priority: int = Field(
        default=1,
        ge=1,
        le=10,
        description="Task priority (1 = highest)"
    )
    step_number: int = Field(
        default=1,
        ge=1,
        description="Sequential step number for ordered execution"
    )
    verification: Optional[str] = Field(
        default=None,
        description="How to verify this step is complete"
    )
    dependencies: List[int] = Field(
        default_factory=list,
        description="List of step numbers that must be completed first"
    )
    status: TodoStatus = Field(
        default=TodoStatus.PENDING,
        description="Current status of the task"
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When the task was completed"
    )
    
    @field_validator("task")
    @classmethod
    def validate_task(cls, v: str) -> str:
        """Ensure task is not empty."""
        if not v or not v.strip():
            raise ValueError("Task description cannot be empty")
        return v.strip()


class SLADecision(BaseModel):
    """
    Complete SLA decision from the AI service.
    
    This model enforces strict validation for all SLA components
    returned by the LLM.
    
    Attributes:
        criticality: SLA criticality level
        sla_delay_hours: Resolution deadline in hours
        justification: Reasoning for the SLA decision
        operator_profile: Recommended operator profile/skills
        todo_list: Ordered list of tasks for the operator
        sla_risk: Current risk of SLA breach
    """
    criticality: SLACriticality = Field(
        ...,
        description="SLA criticality level"
    )
    sla_delay_hours: int = Field(
        ...,
        ge=1,
        le=720,  # Max 30 days
        description="Resolution deadline in hours"
    )
    justification: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Reasoning for the SLA decision"
    )
    operator_profile: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Recommended operator profile/skills"
    )
    todo_list: List[TodoItem] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Ordered list of tasks for the operator"
    )
    sla_risk: SLARisk = Field(
        ...,
        description="Current risk of SLA breach"
    )
    
    # Metadata (not from LLM)
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when SLA was generated"
    )
    model_used: Optional[str] = Field(
        default=None,
        description="LLM model used for generation"
    )
    claim_id: Optional[str] = Field(
        default=None,
        description="Associated claim ID"
    )
    
    @field_validator("justification")
    @classmethod
    def validate_justification(cls, v: str) -> str:
        """Ensure justification is meaningful."""
        if not v or not v.strip():
            raise ValueError("Justification cannot be empty")
        return v.strip()
    
    @field_validator("todo_list")
    @classmethod
    def validate_todo_list(cls, v: List[TodoItem]) -> List[TodoItem]:
        """Ensure todo_list has at least one item."""
        if not v:
            raise ValueError("Todo list must contain at least one task")
        return v
    
    def total_estimated_minutes(self) -> int:
        """
        Return the global SLA delay in minutes.
        NOTE: Individual tasks no longer have timers - this returns the global SLA time.
        """
        return self.sla_delay_hours * 60
    
    def to_storage_dict(self) -> dict:
        """Convert to dictionary for database storage."""
        return {
            "criticality": self.criticality.value,
            "sla_delay_hours": self.sla_delay_hours,
            "justification": self.justification,
            "operator_profile": self.operator_profile,
            "todo_list": [
                {
                    "step_number": item.step_number,
                    "task": item.task,
                    "priority": item.priority,
                    "verification": item.verification,
                    "dependencies": item.dependencies
                    # NOTE: No deadline_minutes - using single global SLA timer
                }
                for item in self.todo_list
            ],
            "sla_risk": self.sla_risk.value,
            "generated_at": self.generated_at.isoformat(),
            "model_used": self.model_used,
            "claim_id": self.claim_id,
            "sla_delay_minutes": self.total_estimated_minutes()  # Global SLA in minutes
        }


class SLAGenerationError(Exception):
    """Exception raised when SLA generation fails."""
    
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message)
        self.cause = cause
        self.message = message


class LLMResponseError(SLAGenerationError):
    """Exception raised when LLM response is invalid or malformed."""
    pass


class LLMConnectionError(SLAGenerationError):
    """Exception raised when connection to LLM fails."""
    pass
