#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="036"
SKILL_SLUG="api-caching-redis-stampede"
REPO_URL="https://github.com/vbc-official/api-caching-redis-stampede.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Workload Profile" "Read/write ratio, acceptable staleness window, and hot-key distribution."
  printf '  - %s: %s\n' "Payload Characteristics" "Average serialized size, compression needs, and whether negative caching (404/empty) is needed."
  printf '  - %s: %s\n' "Redis Setup" "Maxmemory eviction policy (for example, allkeys-lru or volatile-lru) and cluster sharding."
  printf '  - %s: %s\n' "Invalidation Triggers" "Events or mutations that must evict or update cached entries."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Versioned cache client wrapper with TTL jitter, negative caching, and circuit-breaker fallback."
  printf '%s\n' "2. [ ] Singleflight/coalescing loader preventing concurrent miss storms."
  printf '%s\n' "3. [ ] Post-commit cache invalidation hooks on mutating endpoints."
  printf '%s\n' "4. [ ] Hit/miss/error metrics and load test confirming stampede suppression."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
