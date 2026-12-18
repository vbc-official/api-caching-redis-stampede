#!/usr/bin/env python3
"""Python runner and input validator for api-caching-redis-stampede."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "036",
  "slug": "api-caching-redis-stampede",
  "title": "Redis Caching Strategies, TTL Jitter, and Stampede Prevention",
  "description": "Implements high-hit-rate Redis caching with cache-aside and write-through patterns, randomized TTL jitter, singleflight stampede protection, and safe invalidation.",
  "category": "Backend & API Architecture",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Workload Profile",
      "detail": "Read/write ratio, acceptable staleness window, and hot-key distribution."
    },
    {
      "field": "Payload Characteristics",
      "detail": "Average serialized size, compression needs, and whether negative caching (404/empty) is needed."
    },
    {
      "field": "Redis Setup",
      "detail": "Maxmemory eviction policy (for example, allkeys-lru or volatile-lru) and cluster sharding."
    },
    {
      "field": "Invalidation Triggers",
      "detail": "Events or mutations that must evict or update cached entries."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Design Versioned Cache Keys and Serialization",
      "actions": [
        "Namespace keys with service, version, and entity: {env}:svc:v2:product:{id} so schema changes never deserialize stale shapes.",
        "Compress payloads above ~2KB (zstd/gzip) and avoid caching unbounded lists in a single key."
      ]
    },
    {
      "stepTitle": "Implement Cache-Aside with TTL Jitter",
      "actions": [
        "Compute effective_ttl = base_ttl + random(0, jitter_range) (for example, 300s +/- 15%) on every write.",
        "Cache explicit negative/not-found sentinels with a short TTL (for example, 30s) to block cache-penetration attacks on missing IDs."
      ]
    },
    {
      "stepTitle": "Add Stampede Protection (Singleflight / Early Recomputation)",
      "actions": [
        "Wrap cache-miss DB loaders in an in-process singleflight/promise-coalescing map so N concurrent misses in a pod trigger only 1 DB query.",
        "For ultra-hot keys across many pods, use a short Redis lock or probabilistic early expiration (XFetch) to refresh before hard expiry."
      ]
    },
    {
      "stepTitle": "Implement Safe Invalidation and Fallback",
      "actions": [
        "Invalidate cache keys after DB commit (delete-on-write) rather than updating cache before commit.",
        "Treat Redis errors as cache misses with a circuit breaker so Redis blips degrade gracefully to DB rather than returning 500."
      ]
    },
    {
      "stepTitle": "Instrument Hit Rate and Eviction Metrics",
      "actions": [
        "Track cache_hits, cache_misses, cache_errors, and key_evictions per key prefix.",
        "Verify Redis maxmemory-policy is configured appropriately and alert if eviction rate spikes."
      ]
    }
  ],
  "rules": [
    "TTL Jitter: ttl = base_ttl * (1 + uniform(-0.1, 0.1)).",
    "Cache-aside write order: Update DB -> Commit -> Delete Cache Key (never Delete Cache -> Update DB without locks, or stale concurrent reads will repopulate old data).",
    "Hard cap negative-cache TTLs (15-60s) to avoid prolonged false 404s after creation."
  ],
  "pitfalls": [
    "Using no-eviction in Redis for a cache instance, causing all writes to fail with OOM when memory fills.",
    "Setting identical fixed TTLs on bulk-warmed keys, causing synchronized mass expiration and DB overload.",
    "Caching user-specific data under a shared non-tenant-scoped key."
  ],
  "checklist": [
    "Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback.",
    "Singleflight/coalescing loader preventing concurrent miss storms.",
    "Post-commit cache invalidation hooks on mutating endpoints.",
    "Hit/miss/error metrics and load test confirming stampede suppression."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
