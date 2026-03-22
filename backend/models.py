"""Pydantic models for request/response validation."""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator
import re


class ConvertURLRequest(BaseModel):
    url: str = Field(..., description="URL to a PDF (arXiv, direct link, etc.)")
    api_key: str = Field(..., description="Provider API key")
    provider: str = Field("gemini", description="LLM provider: gemini, claude, or groq")
    model: str = Field("", description="Model ID (uses provider default if empty)")
    framework: str = Field("pytorch", description="ML framework: pytorch, tensorflow, or jax")
    difficulty: str = Field("intermediate", description="Difficulty: beginner, intermediate, or advanced")

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("API key is required")
        return v

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("gemini", "claude", "groq"):
            raise ValueError("Provider must be gemini, claude, or groq")
        return v


class ProgressEvent(BaseModel):
    step: int
    name: str
    detail: str
    extra: dict | None = None


class CompletionEvent(BaseModel):
    job_id: str
    size_kb: int


class HistoryRecord(BaseModel):
    job_id: str
    title: str = ""
    authors: str = ""
    provider: str = ""
    model: str = ""
    framework: str = ""
    difficulty: str = ""
    size_kb: int = 0
    timestamp: str = ""