#!/usr/bin/env bash
# Hugo preview plus the editor helper.
# Hugo serves the site. tools/preview_admin.py writes markdown on save.
# Default: both stay on 127.0.0.1. The phone cannot reach them.
# LAN=1: one origin on this wifi for reading and saving. Writes need
# PREVIEW_TOKEN. Git commit and push stay on 127.0.0.1.

set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
PORT=${1:-1515}
ADMIN_PORT=${HUGO_PREVIEW_ADMIN_PORT:-1516}
HUGO_PORT=${HUGO_PREVIEW_INTERNAL_PORT:-1517}
# Hugo only allows os.Getenv for names starting with HUGO_.
export HUGO_PREVIEW_ADMIN_PORT="$ADMIN_PORT"
unset HUGO_PREVIEW_SAME_ORIGIN

admin_pid=""
proxy_pid=""

cleanup() {
  if [ -n "$proxy_pid" ]; then
    kill "$proxy_pid" 2>/dev/null || true
    wait "$proxy_pid" 2>/dev/null || true
  fi
  if [ -n "$admin_pid" ]; then
    kill "$admin_pid" 2>/dev/null || true
    wait "$admin_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

wait_ready() {
  local url=$1
  local label=$2
  local ready=0
  for _ in $(seq 1 30); do
    if python3 -c "import urllib.request; urllib.request.urlopen('${url}', timeout=0.3)" >/dev/null 2>&1; then
      ready=1
      break
    fi
    sleep 0.1
  done
  if [ "$ready" != 1 ]; then
    echo "${label} did not start" >&2
    exit 1
  fi
}

hugo_args=(server -D --navigateToChanged --port "$PORT" --openBrowser)
if [ -n "${LAN:-}" ]; then
  if [ -z "${PREVIEW_TOKEN:-}" ]; then
    echo "LAN=1 needs PREVIEW_TOKEN in the environment. No token, no writes." >&2
    exit 1
  fi
  if [ "$HUGO_PORT" = "$PORT" ] || [ "$HUGO_PORT" = "$ADMIN_PORT" ]; then
    echo "internal hugo port ${HUGO_PORT} collides with ${PORT} or ${ADMIN_PORT}" >&2
    exit 1
  fi
  lan_ip=$(ip -4 route get 1.1.1.1 | awk '{for (i=1;i<=NF;i++) if ($i=="src") {print $(i+1); exit}}')
  if [ -z "$lan_ip" ]; then
    echo "LAN=1 but no IPv4 address found" >&2
    exit 1
  fi
  export HUGO_PREVIEW_SAME_ORIGIN=1
  echo "LAN preview: http://${lan_ip}:${PORT}/"
  echo "Saves need PREVIEW_TOKEN from this shell. The phone will ask for it."
  echo "Publish stays on this machine: http://127.0.0.1:${PORT}/admin/"
  python3 "$ROOT/tools/preview_admin.py" --lan-proxy --bind 0.0.0.0 --port "$PORT" --hugo-port "$HUGO_PORT" \
    --allow-origin "http://${lan_ip}:${PORT}" &
  proxy_pid=$!
  python3 "$ROOT/tools/preview_admin.py" --bind 127.0.0.1 --port "$ADMIN_PORT" --hugo-port "$PORT" &
  admin_pid=$!
  wait_ready "http://127.0.0.1:${PORT}/api/health" "LAN preview"
  wait_ready "http://127.0.0.1:${ADMIN_PORT}/api/health" "preview admin"
  hugo_args=(server -D --navigateToChanged --bind 127.0.0.1 --port "$HUGO_PORT" \
    --liveReloadPort "$PORT" --baseURL "http://${lan_ip}:${PORT}/" --appendPort=false --openBrowser)
else
  python3 "$ROOT/tools/preview_admin.py" --bind 127.0.0.1 --port "$ADMIN_PORT" --hugo-port "$PORT" &
  admin_pid=$!
  wait_ready "http://127.0.0.1:${ADMIN_PORT}/api/health" "preview admin"
  echo "Editor writes through http://127.0.0.1:${ADMIN_PORT} (this machine only)"
fi

hugo "${hugo_args[@]}"
