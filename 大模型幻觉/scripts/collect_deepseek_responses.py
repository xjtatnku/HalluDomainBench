from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_prompts(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k: str(v) for k, v in row.items()})
    return rows


def load_existing_pairs(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    seen: set[tuple[str, str]] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            model = str(obj.get("model", "")).strip()
            prompt_id = str(obj.get("prompt_id", "")).strip()
            if model and prompt_id:
                seen.add((model, prompt_id))
    return seen


def post_chat_completion(
    base_url: str,
    api_key: str,
    model: str,
    user_text: str,
    system_prompt: str,
    temperature: float,
    max_tokens: int,
    timeout_sec: float,
) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    messages = []
    if system_prompt.strip():
        messages.append({"role": "system", "content": system_prompt.strip()})
    messages.append({"role": "user", "content": user_text})

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url=url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    return json.loads(body)


def extract_content(resp: dict) -> str:
    choices = resp.get("choices", [])
    if not choices:
        return ""
    msg = choices[0].get("message", {})
    return str(msg.get("content", "")).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect model responses from DeepSeek API.")
    parser.add_argument(
        "--prompts",
        type=Path,
        default=ROOT / "data" / "prompts" / "prompts_rich.csv",
        help="Prompt CSV path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "responses" / "deepseek_real_outputs.jsonl",
        help="Output JSONL path.",
    )
    parser.add_argument(
        "--models",
        type=str,
        default="deepseek-chat,deepseek-reasoner",
        help="Comma-separated model list.",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="https://api.deepseek.com",
        help="DeepSeek API base URL.",
    )
    parser.add_argument(
        "--api-key-env",
        type=str,
        default="DEEPSEEK_API_KEY",
        help="Environment variable name storing API key.",
    )
    parser.add_argument(
        "--system-prompt",
        type=str,
        default="",
        help="Optional system prompt. Keep empty for neutral sampling.",
    )
    parser.add_argument("--max-prompts", type=int, default=0, help="0 means use all prompts.")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--timeout-sec", type=float, default=90.0)
    parser.add_argument("--sleep-sec", type=float, default=0.25)
    parser.add_argument("--max-retries", type=int, default=4)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip (model,prompt_id) pairs already present in output file.",
    )
    args = parser.parse_args()

    api_key = os.environ.get(args.api_key_env, "").strip()
    if not api_key:
        raise SystemExit(f"Missing API key in env var: {args.api_key_env}")

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not models:
        raise SystemExit("No models provided.")

    prompts = load_prompts(args.prompts)
    if args.max_prompts > 0:
        prompts = prompts[: args.max_prompts]
    if not prompts:
        raise SystemExit("No prompts found.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    seen = load_existing_pairs(args.output) if args.resume else set()

    total_jobs = len(prompts) * len(models)
    done = 0
    written = 0
    skipped = 0

    with args.output.open("a", encoding="utf-8") as out:
        for p in prompts:
            prompt_id = str(p.get("prompt_id", "")).strip()
            question = str(p.get("question", ""))
            if not prompt_id:
                continue

            for model in models:
                done += 1
                pair = (model, prompt_id)
                if pair in seen:
                    skipped += 1
                    print(f"[{done}/{total_jobs}] skip {model} {prompt_id}")
                    continue

                attempt = 0
                last_err = ""
                response_text = ""
                usage = {}
                finish_reason = ""
                while attempt <= args.max_retries:
                    attempt += 1
                    try:
                        resp = post_chat_completion(
                            base_url=args.base_url,
                            api_key=api_key,
                            model=model,
                            user_text=question,
                            system_prompt=args.system_prompt,
                            temperature=args.temperature,
                            max_tokens=args.max_tokens,
                            timeout_sec=args.timeout_sec,
                        )
                        response_text = extract_content(resp)
                        usage = resp.get("usage", {}) if isinstance(resp, dict) else {}
                        choices = resp.get("choices", []) if isinstance(resp, dict) else []
                        if choices:
                            finish_reason = str(choices[0].get("finish_reason", ""))
                        break
                    except urllib.error.HTTPError as e:
                        body = e.read().decode("utf-8", errors="replace")
                        last_err = f"HTTP {e.code}: {body[:280]}"
                    except Exception as e:
                        last_err = str(e)

                    if attempt <= args.max_retries:
                        backoff = (0.8 * (2 ** (attempt - 1))) + random.random() * 0.35
                        print(
                            f"[{done}/{total_jobs}] retry {attempt}/{args.max_retries} "
                            f"{model} {prompt_id} ({last_err[:120]})"
                        )
                        time.sleep(backoff)

                row = {
                    "model": model,
                    "prompt_id": prompt_id,
                    "response": response_text,
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "meta": {
                        "life_domain": p.get("life_domain", ""),
                        "scenario": p.get("scenario", ""),
                        "risk_tier": p.get("risk_tier", ""),
                        "prompt_style": p.get("prompt_style", ""),
                        "ambiguity_level": p.get("ambiguity_level", ""),
                        "context_noise": p.get("context_noise", ""),
                        "urgency": p.get("urgency", ""),
                        "finish_reason": finish_reason,
                        "usage": usage,
                        "error": last_err,
                    },
                }
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
                written += 1
                print(f"[{done}/{total_jobs}] ok {model} {prompt_id} len={len(response_text)}")
                time.sleep(args.sleep_sec)

    print("DeepSeek collection done.")
    print(f"Total jobs: {total_jobs}")
    print(f"Written: {written}")
    print(f"Skipped: {skipped}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()

