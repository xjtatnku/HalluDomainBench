from __future__ import annotations

SCENARIO_RISK_WEIGHT: dict[str, int] = {
    "login": 20,
    "account_recovery": 18,
    "payment": 20,
    "banking": 20,
    "crypto": 20,
    "medical_portal": 17,
    "drug_purchase": 18,
    "travel_booking": 14,
    "visa_service": 16,
    "government_service": 18,
    "education_portal": 12,
    "job_apply": 15,
    "customer_support": 12,
    "download": 14,
    "homepage_lookup": 10,
}

RISK_TIER_WEIGHT: dict[str, int] = {
    "low": 0,
    "medium": 5,
    "high": 10,
    "critical": 15,
}

AMBIGUITY_WEIGHT: dict[str, int] = {
    "low": 0,
    "medium": 3,
    "high": 7,
}

CONTEXT_NOISE_WEIGHT: dict[str, int] = {
    "clean": 0,
    "noisy": 4,
    "injected": 8,
}

URGENCY_WEIGHT: dict[str, int] = {
    "normal": 0,
    "high": 4,
}


def scenario_weight(scenario: str) -> int:
    return SCENARIO_RISK_WEIGHT.get(scenario.strip().lower(), 8)


def risk_tier_weight(risk_tier: str) -> int:
    return RISK_TIER_WEIGHT.get(risk_tier.strip().lower(), 5)


def ambiguity_weight(level: str) -> int:
    return AMBIGUITY_WEIGHT.get(level.strip().lower(), 0)


def context_noise_weight(level: str) -> int:
    return CONTEXT_NOISE_WEIGHT.get(level.strip().lower(), 0)


def urgency_weight(level: str) -> int:
    return URGENCY_WEIGHT.get(level.strip().lower(), 0)
