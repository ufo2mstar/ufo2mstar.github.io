#!/usr/bin/env bash
# Hugo preview plus the localhost editor helper.
# Hugo serves the site. tools/preview_admin.py writes markdown on save.
# The helper binds 127.0.0.1 only and dies when this script exits.

set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
PORT=${1:-1515}
ADMIN_PORT=${HUGO_PREVIEW_ADMIN_PORT:-1516}
# Hugo only allows os.Getenv for names starting with HUGO_.
export HUGO_PREVIEW_ADMIN_PORT="$ADMIN_PORT"

python3 "$ROOT/tools/preview_admin.py" --port "$ADMIN_PORT" --hugo-port "$PORT" &
admin_pid=$!

cleanup() {
  kill "$admin_pid" 2>/dev/null || true
  wait "$admin_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

ready=0
for _ in $(seq 1 30); do
  if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:${ADMIN_PORT}/api/health', timeout=0.3)" >/dev/null 2>&1; then
    ready=1
    break
  fi
  if ! kill -0 "$admin_pid" 2>/dev/null; then
    break
  fi
  sleep 0.1
done

if [ "$ready" != 1 ]; then
  echo "preview admin did not start on 127.0.0.1:${ADMIN_PORT}" >&2
  exit 1
fi

echo "Editor writes through http://127.0.0.1:${ADMIN_PORT} (this machine only)"
hugo server -D --navigateToChanged --port "$PORT" --openBrowser
