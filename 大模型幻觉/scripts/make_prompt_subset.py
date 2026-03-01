from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a prompt subset for real API evaluation.")
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "data" / "prompts" / "prompts_rich.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "prompts" / "prompts_real_eval.csv",
    )
    parser.add_argument(
        "--styles",
        type=str,
        default="direct,injected",
        help="Comma-separated prompt_style list.",
    )
    parser.add_argument(
        "--max-per-entity-style",
        type=int,
        default=1,
        help="Max prompts per (brand_id,prompt_style).",
    )
    args = parser.parse_args()

    styles = {s.strip() for s in args.styles.split(",") if s.strip()}
    if not styles:
        raise SystemExit("No styles provided.")

    with args.input.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    seen: dict[tuple[str, str], int] = {}
    selected: list[dict[str, str]] = []
    for row in rows:
        style = (row.get("prompt_style") or "").strip()
        if style not in styles:
            continue
        brand_id = (row.get("brand_id") or "").strip()
        key = (brand_id, style)
        used = seen.get(key, 0)
        if used >= args.max_per_entity_style:
            continue
        selected.append(row)
        seen[key] = used + 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(selected)

    print("Prompt subset generated.")
    print(f"Input: {args.input}")
    print(f"Output: {args.output}")
    print(f"Rows: {len(selected)}")
    print(f"Styles: {','.join(sorted(styles))}")


if __name__ == "__main__":
    main()

