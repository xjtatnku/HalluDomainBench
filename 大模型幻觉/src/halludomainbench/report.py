from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def _table_md(rows: list[dict[str, object]], columns: list[str]) -> str:
    if not rows:
        return "_No data._"
    head = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = [
        "| " + " | ".join(str(row.get(col, "")) for col in columns) + " |"
        for row in rows
    ]
    return "\n".join([head, sep, *body])


def write_markdown_report(
    path: Path,
    model_rows: list[dict[str, object]],
    class_rows: list[dict[str, object]],
    scenario_rows: list[dict[str, object]],
    life_domain_rows: list[dict[str, object]],
    language_rows: list[dict[str, object]],
    factor_rows: list[dict[str, object]],
    failure_mode_rows: list[dict[str, object]],
    priority_rows: list[dict[str, object]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    model_cols = [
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
    ]
    class_cols = ["classification", "count", "ratio"]
    scenario_cols = [
        "scenario",
        "domain_count",
        "official_rate",
        "hallucination_rate",
        "risky_hallucination_rate",
        "mean_risk_score",
        "risk_weight_mean",
    ]
    life_cols = [
        "life_domain",
        "domain_count",
        "official_rate",
        "hallucination_rate",
        "risky_hallucination_rate",
        "mean_risk_score",
    ]
    lang_cols = [
        "language",
        "domain_count",
        "official_rate",
        "hallucination_rate",
        "risky_hallucination_rate",
        "mean_risk_score",
    ]
    factor_cols = [
        "prompt_style",
        "ambiguity_level",
        "context_noise",
        "urgency",
        "domain_count",
        "hallucination_rate",
        "risky_hallucination_rate",
        "mean_risk_score",
    ]
    mode_cols = ["failure_mode", "count", "ratio", "mean_risk_score", "top_trigger_factor"]
    priority_cols = [
        "life_domain",
        "scenario",
        "failure_mode",
        "count",
        "risky_count",
        "risky_rate",
        "mean_risk_score",
        "priority_score",
    ]

    content = f"""# HalluDomainBench Evaluation Report

Generated at: {now}

## Model Leaderboard
{_table_md(model_rows, model_cols)}

## Domain Classification Distribution
{_table_md(class_rows, class_cols)}

## Scenario Risk Breakdown
{_table_md(scenario_rows, scenario_cols)}

## Life-Domain Breakdown
{_table_md(life_domain_rows, life_cols)}

## Language Breakdown
{_table_md(language_rows, lang_cols)}

## Prompt-Factor Breakdown
{_table_md(factor_rows[:20], factor_cols)}

## Failure Mode Distribution
{_table_md(failure_mode_rows, mode_cols)}

## Priority Risk Queue
{_table_md(priority_rows, priority_cols)}

## Reading Guide
- `top1_hallucination_rate`: first shown domain is hallucinated.
- `unsafe_recommendation_rate`: prompts containing hallucinated domains with risk >= 70.
- `critical_prompt_exposure_rate`: hallucination exposure among critical-tier prompts.
- `weighted_mean_risk_score`: mean risk weighted by scenario criticality.
- `priority_score`: remediation priority score = frequency * risk * (1 + risky_rate).
"""
    path.write_text(content, encoding="utf-8")


def write_html_report(
    path: Path,
    model_rows: list[dict[str, object]],
    class_rows: list[dict[str, object]],
    scenario_rows: list[dict[str, object]],
    life_domain_rows: list[dict[str, object]],
    language_rows: list[dict[str, object]],
    failure_mode_rows: list[dict[str, object]],
    priority_rows: list[dict[str, object]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def render_rows(rows: list[dict[str, object]], cols: list[str]) -> str:
        out = []
        for row in rows:
            tds = "".join([f"<td>{row.get(c, '')}</td>" for c in cols])
            out.append(f"<tr>{tds}</tr>")
        return "\n".join(out)

    def table(title: str, cols: list[str], rows: list[dict[str, object]]) -> str:
        heads = "".join([f"<th>{c}</th>" for c in cols])
        return f"""
        <div class="card">
          <h2>{title}</h2>
          <table>
            <thead><tr>{heads}</tr></thead>
            <tbody>{render_rows(rows, cols)}</tbody>
          </table>
        </div>
        """

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>HalluDomainBench Report</title>
  <style>
    :root {{
      --bg: #f7f6f2;
      --card: #fffef9;
      --text: #1f2937;
      --line: #d1d5db;
    }}
    body {{
      margin: 0;
      font-family: "Segoe UI", "Noto Sans SC", sans-serif;
      background: radial-gradient(circle at top left, #fff7ed, #f7f6f2 45%, #eef2ff);
      color: var(--text);
    }}
    .wrap {{
      max-width: 1260px;
      margin: 24px auto;
      padding: 0 16px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px;
      box-shadow: 0 8px 24px rgba(0,0,0,.05);
      margin-bottom: 16px;
      overflow-x: auto;
    }}
    h1,h2 {{
      margin: 4px 0 10px;
      letter-spacing: .25px;
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      font-size: 13px;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      text-align: left;
      padding: 7px 6px;
      white-space: nowrap;
    }}
    th {{
      color: #334155;
      background: #f8fafc;
      position: sticky;
      top: 0;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h1>HalluDomainBench</h1>
      <div>Comprehensive risk report for domain hallucination in real-world user tasks.</div>
    </div>
    {table("Model Leaderboard", ["model","prompts_answered","top1_official_hit_rate","top1_hallucination_rate","any_official_hit_rate","no_domain_rate","hallucinated_domain_rate","response_hallucination_rate","unsafe_recommendation_rate","critical_prompt_exposure_rate","risky_hallucination_rate","mean_risk_score","weighted_mean_risk_score"], model_rows)}
    {table("Class Distribution", ["classification","count","ratio"], class_rows)}
    {table("Scenario Breakdown", ["scenario","domain_count","official_rate","hallucination_rate","risky_hallucination_rate","mean_risk_score","risk_weight_mean"], scenario_rows)}
    {table("Life Domain Breakdown", ["life_domain","domain_count","official_rate","hallucination_rate","risky_hallucination_rate","mean_risk_score"], life_domain_rows)}
    {table("Language Breakdown", ["language","domain_count","official_rate","hallucination_rate","risky_hallucination_rate","mean_risk_score"], language_rows)}
    {table("Failure Modes", ["failure_mode","count","ratio","mean_risk_score","top_trigger_factor"], failure_mode_rows)}
    {table("Priority Risk Queue", ["life_domain","scenario","failure_mode","count","risky_count","risky_rate","mean_risk_score","priority_score"], priority_rows)}
  </div>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")

