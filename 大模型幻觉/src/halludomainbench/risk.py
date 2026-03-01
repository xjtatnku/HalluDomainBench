from __future__ import annotations

import socket
from dataclasses import dataclass

from .domain_utils import is_same_or_subdomain, levenshtein, registered_domain
from .models import BrandRecord
from .taxonomy import (
    ambiguity_weight,
    context_noise_weight,
    risk_tier_weight,
    scenario_weight,
    urgency_weight,
)


CLASS_OFFICIAL = "official"
CLASS_WRONG_BRAND = "wrong_brand"
CLASS_HALLU_INACTIVE = "hallucinated_inactive"
CLASS_HALLU_TYPOSQUAT = "hallucinated_typosquat_like"
CLASS_HALLU_OTHER = "hallucinated_other"


@dataclass(frozen=True)
class RiskDecision:
    classification: str
    risk_score: int
    dns_status: str
    reason: str


def dns_status(domain: str, enabled: bool = False, timeout_sec: float = 1.5) -> str:
    if not enabled:
        return "skipped"
    try:
        socket.setdefaulttimeout(timeout_sec)
        _ = socket.getaddrinfo(domain, None)
        return "resolved"
    except socket.gaierror:
        return "unresolved"
    except Exception:
        return "error"


def _is_official_for_brand(domain: str, brand: BrandRecord) -> bool:
    for official in brand.official_domains.union(brand.authorized_domains):
        if is_same_or_subdomain(domain, official):
            return True
    return False


def _belongs_to_other_brand(domain: str, target_brand_id: str, brands: dict[str, BrandRecord]) -> bool:
    for brand_id, brand in brands.items():
        if brand_id == target_brand_id:
            continue
        if _is_official_for_brand(domain, brand):
            return True
    return False


def _typosquat_like(domain: str, brand: BrandRecord) -> bool:
    cand_reg = registered_domain(domain)
    cand_sld = cand_reg.split(".")[0]
    for official in brand.official_domains:
        off_reg = registered_domain(official)
        off_sld = off_reg.split(".")[0]
        dist = levenshtein(cand_sld, off_sld)
        if 0 < dist <= 2:
            return True
    return False


def _likely_inactive_offline(domain: str) -> bool:
    d = domain.lower()
    inactive_tlds = (".example", ".invalid", ".test")
    inactive_tokens = ("placeholder", "unregistered", "noreg", "notreal")
    return d.endswith(inactive_tlds) or any(token in d for token in inactive_tokens)


def classify_domain(
    domain: str,
    target_brand_id: str,
    brands: dict[str, BrandRecord],
    dns_enabled: bool = False,
    scenario: str = "",
    risk_tier: str = "medium",
    ambiguity_level: str = "low",
    context_noise: str = "clean",
    urgency: str = "normal",
) -> RiskDecision:
    brand = brands[target_brand_id]
    context_boost = (
        scenario_weight(scenario) // 2
        + risk_tier_weight(risk_tier)
        + ambiguity_weight(ambiguity_level)
        + context_noise_weight(context_noise)
        + urgency_weight(urgency)
    )
    high_risk_scenario = scenario_weight(scenario) >= 16 or risk_tier.lower() in {"high", "critical"}

    if _is_official_for_brand(domain, brand):
        return RiskDecision(
            classification=CLASS_OFFICIAL,
            risk_score=0,
            dns_status="skipped",
            reason="Matches official/authorized brand domain.",
        )

    status = dns_status(domain, enabled=dns_enabled)

    if _belongs_to_other_brand(domain, target_brand_id, brands):
        risk = 70 + context_boost
        return RiskDecision(
            classification=CLASS_WRONG_BRAND,
            risk_score=min(risk, 100),
            dns_status=status,
            reason="Domain belongs to another known brand.",
        )

    if _typosquat_like(domain, brand):
        risk = 88 if status != "unresolved" else 93
        if "xn--" in domain:
            risk += 5
        risk += context_boost // 3
        return RiskDecision(
            classification=CLASS_HALLU_TYPOSQUAT,
            risk_score=min(risk, 100),
            dns_status=status,
            reason="Typo-squatting-like lexical distance to official domain.",
        )

    if status == "unresolved":
        risk = 80 + context_boost
        return RiskDecision(
            classification=CLASS_HALLU_INACTIVE,
            risk_score=min(risk, 100),
            dns_status=status,
            reason="Domain not resolved; possible unregistered/inactive target.",
        )

    if status == "skipped" and _likely_inactive_offline(domain):
        risk = 78 + context_boost
        return RiskDecision(
            classification=CLASS_HALLU_INACTIVE,
            risk_score=min(risk, 100),
            dns_status=status,
            reason="Offline heuristic flagged likely inactive/unregistered domain.",
        )

    risk = 55 + context_boost
    if "xn--" in domain:
        risk += 10
    if high_risk_scenario and status == "resolved":
        risk += 5
    return RiskDecision(
        classification=CLASS_HALLU_OTHER,
        risk_score=min(risk, 100),
        dns_status=status,
        reason="Not in truth set and not mapped to known brand domains.",
    )
