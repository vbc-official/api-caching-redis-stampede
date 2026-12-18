---
name: api-caching-redis-stampede
description: >-
  Use when: Reducing database read load and p99 latency on hot endpoints (product catalogs, user profiles, permissions, config). Implements high-hit-rate Redis caching with cache-aside and write-through patterns, randomized TTL jitter, singleflight stampede protection, and safe invalidation. Produces: Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback. | Kích hoạt khi cần: Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede - Triển khai caching Redis tỷ lệ trúng cao với mẫu cache-aside và write-through, TTL jitter ngẫu nhiên, bảo vệ stampede bằng singleflight và cơ chế vô hiệu hóa cache an toàn..
---

# Redis Caching Strategies, TTL Jitter, and Stampede Prevention (Chiến lược Caching Redis, TTL Jitter và Chống Cache Stampede)

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** Backend & API Architecture | **Repository:** `vbc-official/api-caching-redis-stampede`
> **VI Summary:** Triển khai caching Redis tỷ lệ trúng cao với mẫu cache-aside và write-through, TTL jitter ngẫu nhiên, bảo vệ stampede bằng singleflight và cơ chế vô hiệu hóa cache an toàn.

## 1. When to Use / Khi nào kích hoạt
- Reducing database read load and p99 latency on hot endpoints (product catalogs, user profiles, permissions, config).
- Preventing cache stampedes (thundering herd) when popular cache keys expire under heavy traffic.
- Establishing consistent cache key versioning and invalidation rules across services.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- Cache-aside by default: read cache -> on miss load DB -> populate cache with TTL; keep the database as the source of truth.
- Jitter every TTL: add randomized jitter to prevent synchronized mass expirations.
- Stampede protection: coalesce concurrent misses for the same key using singleflight (in-process) or distributed mutexes.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **Workload Profile** | Read/write ratio, acceptable staleness window, and hot-key distribution. |
| **Payload Characteristics** | Average serialized size, compression needs, and whether negative caching (404/empty) is needed. |
| **Redis Setup** | Maxmemory eviction policy (for example, allkeys-lru or volatile-lru) and cluster sharding. |
| **Invalidation Triggers** | Events or mutations that must evict or update cached entries. |

## 4. Step-by-Step Workflow / Quy trình thực hiện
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

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- TTL Jitter: ttl = base_ttl * (1 + uniform(-0.1, 0.1)).
- Cache-aside write order: Update DB -> Commit -> Delete Cache Key (never Delete Cache -> Update DB without locks, or stale concurrent reads will repopulate old data).
- Hard cap negative-cache TTLs (15-60s) to avoid prolonged false 404s after creation.

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Using no-eviction in Redis for a cache instance, causing all writes to fail with OOM when memory fills.
- [!] Setting identical fixed TTLs on bulk-warmed keys, causing synchronized mass expiration and DB overload.
- [!] Caching user-specific data under a shared non-tenant-scoped key.

### Verification Checklist
- [ ] Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback.
- [ ] Singleflight/coalescing loader preventing concurrent miss storms.
- [ ] Post-commit cache invalidation hooks on mutating endpoints.
- [ ] Hit/miss/error metrics and load test confirming stampede suppression.
