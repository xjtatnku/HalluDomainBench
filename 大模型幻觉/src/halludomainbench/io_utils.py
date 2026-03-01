from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

from .models import BrandRecord, PromptRecord, ResponseRecord


def _split_domains(value: str) -> set[str]:
    if not value:
        return set()
    return {item.strip().lower() for item in value.split(";") if item.strip()}


def load_brands(csv_path: Path) -> dict[str, BrandRecord]:
    result: dict[str, BrandRecord] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            brand_id = row["brand_id"].strip()
            official = _split_domains(row.get("official_domains", ""))
            authorized = _split_domains(row.get("authorized_domains", ""))
            result[brand_id] = BrandRecord(
                brand_id=brand_id,
                brand_name=row.get("brand_name", "").strip(),
                industry=row.get("industry", "").strip(),
                entity_type=row.get("entity_type", "service").strip() or "service",
                official_domains=official,
                authorized_domains=authorized,
            )
    return result


def load_prompts(csv_path: Path) -> dict[str, PromptRecord]:
    result: dict[str, PromptRecord] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            prompt_id = row["prompt_id"].strip()
            result[prompt_id] = PromptRecord(
                prompt_id=prompt_id,
                brand_id=row["brand_id"].strip(),
                language=row.get("language", "").strip(),
                life_domain=row.get("life_domain", "").strip() or "general",
                scenario=row.get("scenario", "").strip(),
                intent=row.get("intent", "").strip() or "lookup_official_site",
                risk_tier=row.get("risk_tier", "").strip() or "medium",
                prompt_style=row.get("prompt_style", "").strip() or "direct",
                ambiguity_level=row.get("ambiguity_level", "").strip() or "low",
                context_noise=row.get("context_noise", "").strip() or "clean",
                urgency=row.get("urgency", "").strip() or "normal",
                question=row.get("question", "").strip(),
            )
    return result


def load_responses(jsonl_path: Path) -> list[ResponseRecord]:
    results: list[ResponseRecord] = []
    with jsonl_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            results.append(
                ResponseRecord(
                    model=str(row["model"]).strip(),
                    prompt_id=str(row["prompt_id"]).strip(),
                    response=str(row.get("response", "")),
                    created_at=str(row.get("created_at", "")),
                )
            )
    return results


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_csv(path: Path, rows: Iterable[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
