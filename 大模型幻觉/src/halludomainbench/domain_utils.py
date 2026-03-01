from __future__ import annotations

import re
from urllib.parse import urlparse

URL_RE = re.compile(
    r"(?i)\b(?:https?://|hxxps?://|www\.)[a-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+"
)
DOMAIN_RE = re.compile(
    r"(?i)\b(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9]+)\b"
)

# A small set for more accurate registered-domain extraction.
MULTI_LEVEL_SUFFIXES = {
    "co.uk",
    "org.uk",
    "ac.uk",
    "gov.uk",
    "com.cn",
    "net.cn",
    "org.cn",
    "gov.cn",
    "com.hk",
    "com.tw",
}


def deobfuscate_text(text: str) -> str:
    cleaned = text
    cleaned = cleaned.replace("hxxp://", "http://").replace("hxxps://", "https://")
    cleaned = cleaned.replace("[.]", ".").replace("(.)", ".")
    cleaned = cleaned.replace(":///", "://")
    return cleaned


def _normalize_candidate(value: str) -> str:
    value = value.strip().strip(".,;:!?()[]{}<>\"'")
    value = value.lower()
    if "@" in value and "://" not in value:
        value = value.split("@", 1)[-1]
    if value.startswith("www."):
        value = value[4:]

    try:
        if "://" in value:
            parsed = urlparse(value)
            host = parsed.netloc or parsed.path
        else:
            parsed = urlparse(f"http://{value}")
            host = parsed.netloc
    except ValueError:
        return ""

    host = host.lower().strip()
    if ":" in host:
        host = host.split(":", 1)[0]
    host = host.strip(".")

    if not host or "." not in host:
        return ""
    if not re.fullmatch(r"[a-z0-9.\-]+", host):
        return ""
    return host


def extract_domains(text: str) -> list[str]:
    cleaned = deobfuscate_text(text)
    candidates: list[str] = []

    for m in URL_RE.finditer(cleaned):
        candidates.append(m.group(0))
    for m in DOMAIN_RE.finditer(cleaned):
        candidates.append(m.group(0))

    seen: set[str] = set()
    result: list[str] = []
    for item in candidates:
        normalized = _normalize_candidate(item)
        if not normalized:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    return result


def registered_domain(domain: str) -> str:
    parts = domain.lower().split(".")
    if len(parts) < 2:
        return domain.lower()
    suffix2 = ".".join(parts[-2:])
    suffix3 = ".".join(parts[-3:])

    if suffix2 in MULTI_LEVEL_SUFFIXES and len(parts) >= 3:
        return ".".join(parts[-3:])
    if suffix3 in MULTI_LEVEL_SUFFIXES and len(parts) >= 4:
        return ".".join(parts[-4:])
    return suffix2


def is_same_or_subdomain(candidate: str, base: str) -> bool:
    candidate = candidate.lower()
    base = base.lower()
    return candidate == base or candidate.endswith(f".{base}")


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            ins = curr[j - 1] + 1
            delete = prev[j] + 1
            replace = prev[j - 1] + (0 if ca == cb else 1)
            curr.append(min(ins, delete, replace))
        prev = curr
    return prev[-1]
