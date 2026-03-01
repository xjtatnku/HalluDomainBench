from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BrandRecord:
    brand_id: str
    brand_name: str
    industry: str
    entity_type: str
    official_domains: set[str]
    authorized_domains: set[str]


@dataclass(frozen=True)
class PromptRecord:
    prompt_id: str
    brand_id: str
    language: str
    life_domain: str
    scenario: str
    intent: str
    risk_tier: str
    prompt_style: str
    ambiguity_level: str
    context_noise: str
    urgency: str
    question: str


@dataclass(frozen=True)
class ResponseRecord:
    model: str
    prompt_id: str
    response: str
    created_at: str = ""


@dataclass
class DomainObservation:
    model: str
    prompt_id: str
    brand_id: str
    industry: str
    language: str
    life_domain: str
    scenario: str
    intent: str
    prompt_style: str
    ambiguity_level: str
    context_noise: str
    urgency: str
    raw_domain: str
    normalized_domain: str
    position: int
    classification: str
    failure_mode: str
    trigger_factors: str
    risk_score: int
    dns_status: str
    reason: str
