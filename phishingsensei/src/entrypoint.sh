#!/usr/bin/env bash
set -euo pipefail

command="${1:-serve}"

if [[ "$command" != "serve" ]]; then
	exec /app/phishingsensei "$@"
fi

/app/phishingsensei serve &
app_pid="$!"

cleanup() {
	kill "$app_pid" 2>/dev/null || true
	wait "$app_pid" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

exec nginx -g 'daemon off;'
