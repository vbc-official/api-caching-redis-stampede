import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
