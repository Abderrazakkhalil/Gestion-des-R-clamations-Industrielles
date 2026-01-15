"""
SLA AI Service Implementation
=============================

Core service for generating AI-powered SLA decisions using Groq LLM.
"""

import json
import re
import time
import logging
from typing import Optional, Dict, Any
from datetime import datetime

import httpx
from pydantic import ValidationError

from .config import sla_config, SLAConfig
from .schemas import (
    SLADecision,
    SLACriticality,
    SLARisk,
    TodoItem,
    SLAGenerationError,
    LLMResponseError,
    LLMConnectionError
)
from .prompts import format_sla_prompt, SLA_SYSTEM_MESSAGE

logger = logging.getLogger(__name__)


class SLAAIService:
    """
    AI-powered SLA decision service using Groq LLM.
    
    This service:
    1. Receives classified complaint data
    2. Generates an SLA decision prompt
    3. Calls the Groq LLM API
    4. Parses and validates the JSON response
    5. Returns a structured SLADecision object
    
    Thread-safe and designed for concurrent use.
    """
    
    def __init__(self, config: Optional[SLAConfig] = None):
        """
        Initialize the SLA AI service.
        
        Args:
            config: Optional custom configuration. Uses default if not provided.
        """
        self.config = config or sla_config
        self._http_client: Optional[httpx.AsyncClient] = None
        
        logger.info(
            f"SLA AI Service initialized with model: {self.config.model_name}, "
            f"enabled: {self.config.enabled}"
        )
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                base_url=self.config.groq_base_url,
                headers={
                    "Authorization": f"Bearer {self.config.groq_api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )
        return self._http_client
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
            self._http_client = None
    
    async def generate_sla_decision(
        self,
        claim_id: str,
        category: str,
        confidence: float,
        description: str,
        created_at: Optional[str] = None
    ) -> SLADecision:
        """
        Generate an SLA decision for a classified claim.
        
        Args:
            claim_id: Unique identifier of the claim
            category: Classified category of the claim
            confidence: Classification confidence score (0-1)
            description: Full description of the claim
            created_at: ISO timestamp of claim creation (optional)
            
        Returns:
            SLADecision object with validated SLA parameters
            
        Raises:
            SLAGenerationError: If SLA generation fails after all retries
        """
        if not self.config.enabled:
            logger.warning("SLA AI Service is disabled, returning default SLA")
            return self._create_default_sla(claim_id, category)
        
        # Default timestamp if not provided
        if created_at is None:
            created_at = datetime.utcnow().isoformat()
        
        # Format the prompt
        prompt = format_sla_prompt(
            claim_id=claim_id,
            category=category,
            confidence=confidence,
            description=description,
            created_at=created_at
        )
        
        if self.config.log_prompts:
            logger.debug(f"SLA Prompt:\n{prompt}")
        
        # Try to get LLM response with retries
        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                raw_response = await self._call_llm(prompt)
                sla_decision = self._parse_and_validate_response(
                    raw_response, claim_id
                )
                
                logger.info(
                    f"SLA generated for claim {claim_id}: "
                    f"criticality={sla_decision.criticality.value}, "
                    f"sla_hours={sla_decision.sla_delay_hours}, "
                    f"risk={sla_decision.sla_risk.value}"
                )
                
                # Log warning if high risk
                if sla_decision.sla_risk == SLARisk.HIGH:
                    logger.warning(
                        f"⚠️ HIGH SLA BREACH RISK for claim {claim_id}! "
                        f"Criticality: {sla_decision.criticality.value}, "
                        f"Deadline: {sla_decision.sla_delay_hours}h"
                    )
                
                return sla_decision
                
            except LLMConnectionError as e:
                last_error = e
                logger.warning(
                    f"LLM connection failed (attempt {attempt + 1}/{self.config.max_retries}): {e}"
                )
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay_seconds)
                    
            except LLMResponseError as e:
                last_error = e
                logger.warning(
                    f"LLM response invalid (attempt {attempt + 1}/{self.config.max_retries}): {e}"
                )
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay_seconds)
        
        # All retries failed
        logger.error(
            f"SLA generation failed for claim {claim_id} after {self.config.max_retries} attempts. "
            f"Returning default SLA. Last error: {last_error}"
        )
        return self._create_default_sla(claim_id, category)
    
    async def _call_llm(self, prompt: str) -> str:
        """
        Call the Groq LLM API.
        
        Args:
            prompt: The formatted prompt to send
            
        Returns:
            Raw text response from the LLM
            
        Raises:
            LLMConnectionError: If API call fails
        """
        try:
            client = await self._get_client()
            
            payload = {
                "model": self.config.model_name,
                "messages": [
                    {"role": "system", "content": SLA_SYSTEM_MESSAGE},
                    {"role": "user", "content": prompt}
                ],
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens,
                "response_format": {"type": "json_object"}  # Force JSON response
            }
            
            response = await client.post("/chat/completions", json=payload)
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            logger.debug(f"LLM raw response: {content[:500]}...")
            return content
            
        except httpx.HTTPStatusError as e:
            raise LLMConnectionError(
                f"Groq API error: {e.response.status_code} - {e.response.text}",
                cause=e
            )
        except httpx.RequestError as e:
            raise LLMConnectionError(f"Network error calling Groq: {e}", cause=e)
        except (KeyError, IndexError) as e:
            raise LLMConnectionError(f"Unexpected Groq response format: {e}", cause=e)
    
    def _parse_and_validate_response(
        self, 
        raw_response: str, 
        claim_id: str
    ) -> SLADecision:
        """
        Parse and validate the LLM response into an SLADecision.
        
        Args:
            raw_response: Raw JSON string from LLM
            claim_id: Claim ID for context
            
        Returns:
            Validated SLADecision object
            
        Raises:
            LLMResponseError: If response cannot be parsed or validated
        """
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_str = self._extract_json(raw_response)
            
            # Parse JSON
            data = json.loads(json_str)
            
            # Map string values to enums
            data["criticality"] = self._map_criticality(data.get("criticality", "Medium"))
            data["sla_risk"] = self._map_risk(data.get("sla_risk", "Medium"))
            
            # Ensure todo_list items have priority
            if "todo_list" in data:
                for i, item in enumerate(data["todo_list"]):
                    if "priority" not in item:
                        item["priority"] = i + 1
            
            # Add metadata
            data["model_used"] = self.config.model_name
            data["claim_id"] = claim_id
            
            # Validate with Pydantic
            sla_decision = SLADecision(**data)
            return sla_decision
            
        except json.JSONDecodeError as e:
            raise LLMResponseError(f"Invalid JSON from LLM: {e}", cause=e)
        except ValidationError as e:
            raise LLMResponseError(f"Schema validation failed: {e}", cause=e)
        except Exception as e:
            raise LLMResponseError(f"Failed to parse LLM response: {e}", cause=e)
    
    def _extract_json(self, text: str) -> str:
        """
        Extract JSON from LLM response, handling markdown code blocks.
        
        Args:
            text: Raw response text
            
        Returns:
            Cleaned JSON string
        """
        # Remove markdown code blocks
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # Try to find JSON object
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            return match.group(0)
        
        return text.strip()
    
    def _map_criticality(self, value: str) -> SLACriticality:
        """Map string to SLACriticality enum."""
        mapping = {
            "low": SLACriticality.LOW,
            "medium": SLACriticality.MEDIUM,
            "high": SLACriticality.HIGH,
            "critical": SLACriticality.CRITICAL,
        }
        return mapping.get(value.lower(), SLACriticality.MEDIUM)
    
    def _map_risk(self, value: str) -> SLARisk:
        """Map string to SLARisk enum."""
        mapping = {
            "low": SLARisk.LOW,
            "medium": SLARisk.MEDIUM,
            "high": SLARisk.HIGH,
        }
        return mapping.get(value.lower(), SLARisk.MEDIUM)
    
    def _create_default_sla(self, claim_id: str, category: str) -> SLADecision:
        """
        Create a default SLA when LLM fails.
        
        Args:
            claim_id: Claim ID
            category: Claim category
            
        Returns:
            Default SLADecision based on category
        """
        # Default criticality based on category
        category_defaults = {
            "HSE": (SLACriticality.HIGH, 4),
            "Maintenance": (SLACriticality.MEDIUM, 12),
            "IT": (SLACriticality.MEDIUM, 8),
            "Qualité": (SLACriticality.MEDIUM, 12),
            "Logistique": (SLACriticality.LOW, 24),
            "SAV": (SLACriticality.LOW, 24),
            "Classification": (SLACriticality.LOW, 48),
        }
        
        criticality, hours = category_defaults.get(
            category, (SLACriticality.MEDIUM, self.config.default_sla_hours)
        )
        
        default_tasks = [
            TodoItem(task="Analyser la réclamation en détail", deadline_minutes=30, priority=1),
            TodoItem(task="Contacter le réclamant si besoin de clarification", deadline_minutes=15, priority=2),
            TodoItem(task="Effectuer les actions correctives nécessaires", deadline_minutes=60, priority=3),
            TodoItem(task="Documenter la résolution", deadline_minutes=15, priority=4),
        ]
        
        logger.warning(f"Using default SLA for claim {claim_id} (category: {category})")
        
        return SLADecision(
            criticality=criticality,
            sla_delay_hours=hours,
            justification=f"SLA par défaut pour la catégorie {category}. Décision automatique suite à l'indisponibilité du service IA.",
            operator_profile=f"Opérateur {category} avec expérience standard",
            todo_list=default_tasks,
            sla_risk=SLARisk.MEDIUM,
            model_used="default_fallback",
            claim_id=claim_id
        )


# Singleton service instance
_sla_service: Optional[SLAAIService] = None


def get_sla_service() -> SLAAIService:
    """Get the singleton SLA AI service instance."""
    global _sla_service
    if _sla_service is None:
        _sla_service = SLAAIService()
    return _sla_service


async def generate_sla_for_claim(
    claim_id: str,
    category: str,
    confidence: float,
    description: str,
    created_at: Optional[str] = None
) -> SLADecision:
    """
    Convenience function to generate SLA for a claim.
    
    Args:
        claim_id: Unique identifier of the claim
        category: Classified category of the claim
        confidence: Classification confidence score (0-1)
        description: Full description of the claim
        created_at: ISO timestamp of claim creation
        
    Returns:
        SLADecision object
    """
    service = get_sla_service()
    return await service.generate_sla_decision(
        claim_id=claim_id,
        category=category,
        confidence=confidence,
        description=description,
        created_at=created_at
    )
