"""Pydantic models for request/response validation."""
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class BulletSpan(BaseModel):
    """Represents a bullet point extracted from LaTeX."""
    id: str
    start: int  # Character index in original .tex
    end: int    # Character index in original .tex
    text: str   # Raw bullet text after \\item


class ParsedResume(BaseModel):
    """Result of parsing a LaTeX resume."""
    full_text: str
    bullet_spans: list[BulletSpan]


class JDKeywords(BaseModel):
    """Keywords extracted from job description."""
    keywords: list[str]
    categories: dict[str, list[str]] = Field(default_factory=dict)


class BulletRewrite(BaseModel):
    """A proposed rewrite for a single bullet."""
    id: str
    rewrite: str
    added_keywords: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)


class BulletShorten(BaseModel):
    """A shortened version of a bullet."""
    id: str
    shortened: str
    chars_removed: int = 0


class EnforcementAction(BaseModel):
    """Record of an action taken during one-page enforcement."""
    iteration: int
    action: str  # "shorten" or "drop"
    bullet_id: str
    original_length: int
    new_length: int
    reason: str


class TailorRequest(BaseModel):
    """Request to tailor a resume."""
    resume_tex: str
    job_description: str
    allow_dropping_bullets: bool = False


class BulletChange(BaseModel):
    """A proposed change to a bullet for the frontend."""
    id: str
    original: str
    proposed: str
    added_keywords: list[str]
    risk_flags: list[str]
    accepted: bool = True  # Default to accepted
    relevance_score: float = 0.0


class TailorResponse(BaseModel):
    """Response from the tailor endpoint."""
    job_id: str
    parsed_bullets: list[BulletSpan]
    jd_keywords: list[str]
    proposed_changes: list[BulletChange]
    tailored_tex: str
    compile_success: bool
    compile_log: str
    page_count: int
    enforcement_actions: list[EnforcementAction]
    pdf_url: Optional[str] = None
    tex_url: Optional[str] = None
    error: Optional[str] = None


class CompileRequest(BaseModel):
    """Request to compile LaTeX with specific changes applied."""
    job_id: str
    accepted_bullet_ids: list[str]


class CompileResponse(BaseModel):
    """Response from compilation."""
    success: bool
    pdf_url: Optional[str] = None
    tex_url: Optional[str] = None
    page_count: int = 0
    compile_log: str = ""
    error: Optional[str] = None
