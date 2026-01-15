"""
SLA AI Configuration
====================

Configuration settings for the SLA AI service with Groq LLM integration.
"""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class SLAConfig(BaseSettings):
    """
    Configuration for SLA AI Service.
    
    Settings can be overridden via environment variables prefixed with SLA_.
    Example: SLA_GROQ_API_KEY, SLA_MODEL_NAME, etc.
    """
    
    model_config = SettingsConfigDict(
        env_prefix="SLA_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Groq LLM Configuration
    groq_api_key: str = Field(
        default="",
        description="Groq API key for LLM access - set via SLA_GROQ_API_KEY environment variable"
    )
    groq_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        description="Groq API base URL"
    )
    
    # Model Settings
    model_name: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model to use for SLA decisions"
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="LLM temperature (lower = more deterministic)"
    )
    max_tokens: int = Field(
        default=1024,
        ge=100,
        le=4096,
        description="Maximum tokens in LLM response"
    )
    
    # SLA Default Settings
    default_sla_hours: int = Field(
        default=24,
        description="Default SLA hours when LLM fails"
    )
    
    # Retry Settings
    max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for LLM calls"
    )
    retry_delay_seconds: float = Field(
        default=1.0,
        description="Delay between retries in seconds"
    )
    
    # Risk Thresholds (in hours)
    high_risk_threshold_hours: int = Field(
        default=4,
        description="SLA remaining hours below which risk is HIGH"
    )
    medium_risk_threshold_hours: int = Field(
        default=8,
        description="SLA remaining hours below which risk is MEDIUM"
    )
    
    # Feature Flags
    enabled: bool = Field(
        default=True,
        description="Enable/disable SLA AI service"
    )
    log_prompts: bool = Field(
        default=False,
        description="Log full prompts for debugging (may contain sensitive data)"
    )


# Singleton configuration instance
sla_config = SLAConfig()
