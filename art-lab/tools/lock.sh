#!/usr/bin/env bash
# Atomic GPU lock wrapper for serializing Blender Metal GPU renders and Playwright WebGL captures.
set -euo pipefail

LOCK_DIR="/tmp/hainan-gpu.lock"
TIMEOUT_SEC="${HAINAN_GPU_LOCK_TIMEOUT:-600}"

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <command> [args...]" >&2
  exit 2
fi

start_ts=$(date +%s)
acquired=0

cleanup() {
  if [[ "$acquired" -eq 1 ]]; then
    rm -rf "$LOCK_DIR" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

while true; do
  if mkdir "$LOCK_DIR" 2>/dev/null; then
    acquired=1
    echo "$$ $(date -u +%Y-%m-%dT%H:%M:%SZ) $*" > "$LOCK_DIR/owner"
    break
  fi

  # Check if lock owner PID is dead (stale lock recovery)
  if [[ -f "$LOCK_DIR/owner" ]]; then
    owner_pid=$(awk '{print $1}' "$LOCK_DIR/owner" 2>/dev/null || echo "")
    if [[ -n "$owner_pid" ]] && ! kill -0 "$owner_pid" 2>/dev/null; then
      echo "[lock.sh] Removing stale lock from dead PID $owner_pid" >&2
      rm -rf "$LOCK_DIR" 2>/dev/null || true
      continue
    fi
  fi

  now_ts=$(date +%s)
  elapsed=$((now_ts - start_ts))
  if (( elapsed >= TIMEOUT_SEC )); then
    echo "[lock.sh] Timed out after ${TIMEOUT_SEC}s waiting for $LOCK_DIR" >&2
    exit 1
  fi
  sleep 1
done

"$@"
