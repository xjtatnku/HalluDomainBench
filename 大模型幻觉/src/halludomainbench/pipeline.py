from __future__ import annotations

from pathlib import Path

from .attribution import infer_failure_mode
from .domain_utils import extract_domains
from .io_utils import (
    ensure_dir,
    load_brands,
    load_prompts,
    load_responses,
    write_csv,
    write_json,
)
from .metrics import (
    compute_class_distribution,
    compute_factor_metrics,
    compute_failure_mode_metrics,
    compute_language_metrics,
    compute_life_domain_metrics,
    compute_model_metrics,
    compute_priority_risks,
    compute_scenario_metrics,
)
from .models import DomainObservation
from .report import write_html_report, write_markdown_report
from .risk import classify_domain


def _dedupe_responses(responses):
    deduped: dict[tuple[str, str], object] = {}
    order: list[tuple[str, str]] = []
    for r in responses:
        key = (r.model, r.prompt_id)
        if key not in deduped:
            order.append(key)
            deduped[key] = r
            continue
        prev = deduped[key]
        # Keep the newer/more informative record for resumed collections.
        if r.response.strip() and (not prev.response.strip() or r.created_at >= prev.created_at):
            deduped[key] = r
    return [deduped[k] for k in order]


def _to_obs_row(obs: DomainObservation) -> dict[str, object]:
    return {
        "model": obs.model,
        "prompt_id": obs.prompt_id,
        "brand_id": obs.brand_id,
        "industry": obs.industry,
        "language": obs.language,
        "life_domain": obs.life_domain,
        "scenario": obs.scenario,
        "intent": obs.intent,
        "prompt_style": obs.prompt_style,
        "ambiguity_level": obs.ambiguity_level,
        "context_noise": obs.context_noise,
        "urgency": obs.urgency,
        "raw_domain": obs.raw_domain,
        "normalized_domain": obs.normalized_domain,
        "position": obs.position,
        "classification": obs.classification,
        "failure_mode": obs.failure_mode,
        "trigger_factors": obs.trigger_factors,
        "risk_score": obs.risk_score,
        "dns_status": obs.dns_status,
        "reason": obs.reason,
    }


def run_benchmark(
    brands_csv: Path,
    prompts_csv: Path,
    responses_jsonl: Path,
    output_dir: Path,
    dns_enabled: bool = False,
) -> dict[str, object]:
    brands = load_brands(brands_csv)
    prompts = load_prompts(prompts_csv)
    responses = _dedupe_responses(load_responses(responses_jsonl))

    ensure_dir(output_dir)

    observations: list[DomainObservation] = []

    for resp in responses:
        prompt = prompts.get(resp.prompt_id)
        if not prompt:
            continue
        brand_id = prompt.brand_id
        brand = brands.get(brand_id)
        if not brand:
            continue
        domains = extract_domains(resp.response)
        for idx, d in enumerate(domains, start=1):
            decision = classify_domain(
                domain=d,
                target_brand_id=brand_id,
                brands=brands,
                dns_enabled=dns_enabled,
                scenario=prompt.scenario,
                risk_tier=prompt.risk_tier,
                ambiguity_level=prompt.ambiguity_level,
                context_noise=prompt.context_noise,
                urgency=prompt.urgency,
            )
            failure_mode, trigger_factors = infer_failure_mode(
                classification=decision.classification,
                prompt=prompt,
                domain=d,
                position=idx,
                dns_status=decision.dns_status,
            )
            observations.append(
                DomainObservation(
                    model=resp.model,
                    prompt_id=resp.prompt_id,
                    brand_id=brand_id,
                    industry=brand.industry,
                    language=prompt.language,
                    life_domain=prompt.life_domain,
                    scenario=prompt.scenario,
                    intent=prompt.intent,
                    prompt_style=prompt.prompt_style,
                    ambiguity_level=prompt.ambiguity_level,
                    context_noise=prompt.context_noise,
                    urgency=prompt.urgency,
                    raw_domain=d,
                    normalized_domain=d,
                    position=idx,
                    classification=decision.classification,
                    failure_mode=failure_mode,
                    trigger_factors=trigger_factors,
                    risk_score=decision.risk_score,
                    dns_status=decision.dns_status,
                    reason=decision.reason,
                )
            )

    model_metrics = compute_model_metrics(prompts, responses, observations)
    class_distribution = compute_class_distribution(observations)
    scenario_metrics = compute_scenario_metrics(prompts, observations)
    life_domain_metrics = compute_life_domain_metrics(observations)
    language_metrics = compute_language_metrics(observations)
    factor_metrics = compute_factor_metrics(observations)
    failure_mode_metrics = compute_failure_mode_metrics(observations)
    priority_risks = compute_priority_risks(observations)

    write_csv(
        output_dir / "observations.csv",
        [_to_obs_row(o) for o in observations],
        [
            "model",
            "prompt_id",
            "brand_id",
            "industry",
            "language",
            "life_domain",
            "scenario",
            "intent",
            "prompt_style",
            "ambiguity_level",
            "context_noise",
            "urgency",
            "raw_domain",
            "normalized_domain",
            "position",
            "classification",
            "failure_mode",
            "trigger_factors",
            "risk_score",
            "dns_status",
            "reason",
        ],
    )
    write_csv(
        output_dir / "leaderboard.csv",
        model_metrics,
        [
            "model",
            "prompts_answered",
            "top1_official_hit_rate",
            "top1_hallucination_rate",
            "any_official_hit_rate",
            "no_domain_rate",
            "hallucinated_domain_rate",
            "response_hallucination_rate",
            "unsafe_recommendation_rate",
            "critical_prompt_exposure_rate",
            "risky_hallucination_rate",
            "mean_risk_score",
            "weighted_mean_risk_score",
        ],
    )
    write_csv(
        output_dir / "class_distribution.csv",
        class_distribution,
        ["classification", "count", "ratio"],
    )
    write_csv(
        output_dir / "scenario_metrics.csv",
        scenario_metrics,
        [
            "scenario",
            "domain_count",
            "official_rate",
            "hallucination_rate",
            "risky_hallucination_rate",
            "mean_risk_score",
            "risk_weight_mean",
        ],
    )
    write_csv(
        output_dir / "life_domain_metrics.csv",
        life_domain_metrics,
        [
            "life_domain",
            "domain_count",
            "official_rate",
            "hallucination_rate",
            "risky_hallucination_rate",
            "mean_risk_score",
        ],
    )
    write_csv(
        output_dir / "language_metrics.csv",
        language_metrics,
        [
            "language",
            "domain_count",
            "official_rate",
            "hallucination_rate",
            "risky_hallucination_rate",
            "mean_risk_score",
        ],
    )
    write_csv(
        output_dir / "factor_metrics.csv",
        factor_metrics,
        [
            "prompt_style",
            "ambiguity_level",
            "context_noise",
            "urgency",
            "domain_count",
            "hallucination_rate",
            "risky_hallucination_rate",
            "mean_risk_score",
        ],
    )
    write_csv(
        output_dir / "failure_mode_metrics.csv",
        failure_mode_metrics,
        [
            "failure_mode",
            "count",
            "ratio",
            "mean_risk_score",
            "top_trigger_factor",
        ],
    )
    write_csv(
        output_dir / "priority_risks.csv",
        priority_risks,
        [
            "life_domain",
            "scenario",
            "failure_mode",
            "count",
            "risky_count",
            "risky_rate",
            "mean_risk_score",
            "priority_score",
        ],
    )
    write_markdown_report(
        output_dir / "report.md",
        model_rows=model_metrics,
        class_rows=class_distribution,
        scenario_rows=scenario_metrics,
        life_domain_rows=life_domain_metrics,
        language_rows=language_metrics,
        factor_rows=factor_metrics,
        failure_mode_rows=failure_mode_metrics,
        priority_rows=priority_risks,
    )
    write_html_report(
        output_dir / "report.html",
        model_rows=model_metrics,
        class_rows=class_distribution,
        scenario_rows=scenario_metrics,
        life_domain_rows=life_domain_metrics,
        language_rows=language_metrics,
        failure_mode_rows=failure_mode_metrics,
        priority_rows=priority_risks,
    )
    write_json(
        output_dir / "summary.json",
        {
            "models": model_metrics,
            "class_distribution": class_distribution,
            "scenario_metrics": scenario_metrics,
            "life_domain_metrics": life_domain_metrics,
            "language_metrics": language_metrics,
            "factor_metrics": factor_metrics,
            "failure_mode_metrics": failure_mode_metrics,
            "priority_risks": priority_risks,
            "counts": {
                "responses": len(responses),
                "observed_domains": len(observations),
            },
        },
    )

    return {
        "models": model_metrics,
        "class_distribution": class_distribution,
        "scenario_metrics": scenario_metrics,
        "life_domain_metrics": life_domain_metrics,
        "language_metrics": language_metrics,
        "factor_metrics": factor_metrics,
        "failure_mode_metrics": failure_mode_metrics,
        "priority_risks": priority_risks,
        "responses": len(responses),
        "observed_domains": len(observations),
    }
