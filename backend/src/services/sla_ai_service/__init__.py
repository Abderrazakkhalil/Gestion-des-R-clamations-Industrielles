"""
SLA AI Service Module
=====================

AI-powered SLA (Service Level Agreement) management for industrial claims.
Uses Groq LLM to analyze classified complaints and generate:
- SLA criticality level
- Resolution deadlines
- Operator to-do lists
- SLA breach risk assessment
"""

from .config import SLAConfig, sla_config
from .schemas import SLADecision, SLACriticality, SLARisk, TodoItem
from .service import SLAAIService, get_sla_service, generate_sla_for_claim
from .prompts import SLA_PROMPT_TEMPLATE

__all__ = [
    "SLAConfig",
    "sla_config",
    "SLADecision",
    "SLACriticality",
    "SLARisk",
    "TodoItem",
    "SLAAIService",
    "SLA_PROMPT_TEMPLATE",
    "get_sla_service",
    "generate_sla_for_claim",
]
