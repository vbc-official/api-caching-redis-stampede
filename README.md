# Redis Caching Strategies, TTL Jitter, and Stampede Prevention (Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede)

> **Category / Danh mục:** Backend & API Architecture | **Repository:** `vbc-official/api-caching-redis-stampede` | **License:** MIT

- **EN:** Implements high-hit-rate Redis caching with cache-aside and write-through patterns, randomized TTL jitter, singleflight stampede protection, and safe invalidation.
- **VI:** **Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede** - Triển khai caching Redis tỷ lệ trúng cao với mẫu cache-aside và write-through, TTL jitter ngẫu nhiên, bảo vệ stampede bằng singleflight và cơ chế vô hiệu hóa cache an toàn.

---

## 1. Overview & Core Capabilities / Tổng quan & Chức năng

This bilingual SEO skill equips AI agents and practitioners with a complete, repeatable execution workflow for **Redis Caching Strategies, TTL Jitter, and Stampede Prevention** (**Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede**):
1. **Input Schema Enforcement / Kiểm tra đầu vào:** Validates 4 required input fields before execution begins.
2. **Structured 5-Step Workflow / Quy trình 5 bước chuẩn:** Guides execution from discovery and standards checks through final deliverable generation.
3. **Guardrails & Quality Gate / Kiểm soát chất lượng:** Enforces domain rules, highlights common failure modes, and provides a 4-item verification checklist.

## 2. When to Use & Sample Prompts / Khi nào sử dụng & Câu lệnh mẫu

- Reducing database read load and p99 latency on hot endpoints (product catalogs, user profiles, permissions, config).
- Preventing cache stampedes (thundering herd) when popular cache keys expire under heavy traffic.
- Establishing consistent cache key versioning and invalidation rules across services.

**Sample Prompts (EN / VI):**
- *"Use `api-caching-redis-stampede` to execute Redis Caching Strategies, TTL Jitter, and Stampede Prevention for my current project."*
- *"Áp dụng skill `api-caching-redis-stampede` (Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede) cho dự án hiện tại và xuất checklist nghiệm thu."*
- *"Generate the required input template and verification checklist for Redis Caching Strategies, TTL Jitter, and Stampede Prevention."*

## 3. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn

- Cache-aside by default: read cache -> on miss load DB -> populate cache with TTL; keep the database as the source of truth.
- Jitter every TTL: add randomized jitter to prevent synchronized mass expirations.
- Stampede protection: coalesce concurrent misses for the same key using singleflight (in-process) or distributed mutexes.

## 4. Required Inputs / Dữ liệu đầu vào

| Input Field | Requirement & Format |
| :--- | :--- |
| **Workload Profile** | Read/write ratio, acceptable staleness window, and hot-key distribution. |
| **Payload Characteristics** | Average serialized size, compression needs, and whether negative caching (404/empty) is needed. |
| **Redis Setup** | Maxmemory eviction policy (for example, allkeys-lru or volatile-lru) and cluster sharding. |
| **Invalidation Triggers** | Events or mutations that must evict or update cached entries. |

**Sample JSON Payload (`input.json`):**
```json
{
  "Workload Profile": "<Read/write ratio, acceptable staleness window, a>",
  "Payload Characteristics": "<Average serialized size, compression needs, and >",
  "Redis Setup": "<Maxmemory eviction policy (for example, allkeys->",
  "Invalidation Triggers": "<Events or mutations that must evict or update ca>"
}
```

## 5. Step-by-Step Workflow / Quy trình thực hiện từng bước

### Step 1: Design Versioned Cache Keys and Serialization
  - Namespace keys with service, version, and entity: {env}:svc:v2:product:{id} so schema changes never deserialize stale shapes.
  - Compress payloads above ~2KB (zstd/gzip) and avoid caching unbounded lists in a single key.

### Step 2: Implement Cache-Aside with TTL Jitter
  - Compute effective_ttl = base_ttl + random(0, jitter_range) (for example, 300s +/- 15%) on every write.
  - Cache explicit negative/not-found sentinels with a short TTL (for example, 30s) to block cache-penetration attacks on missing IDs.

### Step 3: Add Stampede Protection (Singleflight / Early Recomputation)
  - Wrap cache-miss DB loaders in an in-process singleflight/promise-coalescing map so N concurrent misses in a pod trigger only 1 DB query.
  - For ultra-hot keys across many pods, use a short Redis lock or probabilistic early expiration (XFetch) to refresh before hard expiry.

### Step 4: Implement Safe Invalidation and Fallback
  - Invalidate cache keys after DB commit (delete-on-write) rather than updating cache before commit.
  - Treat Redis errors as cache misses with a circuit breaker so Redis blips degrade gracefully to DB rather than returning 500.

### Step 5: Instrument Hit Rate and Eviction Metrics
  - Track cache_hits, cache_misses, cache_errors, and key_evictions per key prefix.
  - Verify Redis maxmemory-policy is configured appropriately and alert if eviction rate spikes.

## 6. Rules, Formulas & Guardrails / Quy tắc & Định mức kiểm soát

- TTL Jitter: ttl = base_ttl * (1 + uniform(-0.1, 0.1)).
- Cache-aside write order: Update DB -> Commit -> Delete Cache Key (never Delete Cache -> Update DB without locks, or stale concurrent reads will repopulate old data).
- Hard cap negative-cache TTLs (15-60s) to avoid prolonged false 404s after creation.

## 7. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu

### Common Pitfalls to Avoid
- [!] Using no-eviction in Redis for a cache instance, causing all writes to fail with OOM when memory fills.
- [!] Setting identical fixed TTLs on bulk-warmed keys, causing synchronized mass expiration and DB overload.
- [!] Caching user-specific data under a shared non-tenant-scoped key.

### Verification Checklist
- [ ] Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback.
- [ ] Singleflight/coalescing loader preventing concurrent miss storms.
- [ ] Post-commit cache invalidation hooks on mutating endpoints.
- [ ] Hit/miss/error metrics and load test confirming stampede suppression.

## 8. Installation & Repository Layout / Hướng dẫn Cài đặt & Cấu trúc Kho

### Quick Install / Cài đặt nhanh
```bash
git clone https://github.com/vbc-official/api-caching-redis-stampede.git
```

- **Antigravity Plugin:** Copy this repository into `%USERPROFILE%\.gemini\config\plugins\api-caching-redis-stampede` (Windows) or `~/.gemini/config/plugins/api-caching-redis-stampede` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** Copy `skills/api-caching-redis-stampede/` into `.agents/skills/api-caching-redis-stampede` or `.claude/skills/api-caching-redis-stampede`.

### Repository Layout / Cấu trúc tệp
```text
api-caching-redis-stampede/
├── SKILL.md                              # Bilingual EN/VI agent instruction specification
├── skills/api-caching-redis-stampede/SKILL.md         # Plugin-compatible skill path
├── plugin.json                           # Antigravity plugin manifest
├── README.md                             # Bilingual EN/VI user & SEO guide
└── assets/icon.svg
```

## License / Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
