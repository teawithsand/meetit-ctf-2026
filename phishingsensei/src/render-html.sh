#!/usr/bin/env bash
set -euo pipefail

html_path="${1:-}"
output_path="${2:-}"

if [[ -z "$html_path" || -z "$output_path" ]]; then
	echo "usage: render-html.sh <html_path> <output_path>" >&2
	exit 1
fi

if [[ ! -f "$html_path" ]]; then
	echo "Input HTML file is unavailable." >&2
	exit 1
fi

mkdir -p "$(dirname "$output_path")"

runtime_dir="$(mktemp -d /tmp/phishingsensei-render.XXXXXX)"
cleanup() {
	rm -rf "$runtime_dir"
}
trap cleanup EXIT

export HOME="$runtime_dir"
export XDG_RUNTIME_DIR="$runtime_dir/xdg"
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

log_path="$runtime_dir/chromium.log"
render_url="file://$html_path"

run_chromium() {
	timeout 30s chromium \
		--headless=new \
		--disable-gpu \
		--disable-dev-shm-usage \
		--disable-software-rasterizer \
		--disable-background-networking \
		--disable-component-update \
		--no-first-run \
		--no-default-browser-check \
		--hide-scrollbars \
		--run-all-compositor-stages-before-draw \
		--virtual-time-budget=1000 \
		--window-size=1280,1024 \
		--user-data-dir="$runtime_dir/profile" \
		--no-sandbox \
		--screenshot="$output_path" \
		"$render_url" \
		>>"$log_path" 2>&1
}

if ! run_chromium; then
	timeout 30s chromium \
		--headless=new \
		--disable-gpu \
		--disable-dev-shm-usage \
		--disable-software-rasterizer \
		--disable-background-networking \
		--disable-component-update \
		--no-first-run \
		--no-default-browser-check \
		--hide-scrollbars \
		--run-all-compositor-stages-before-draw \
		--virtual-time-budget=1000 \
		--window-size=1280,1024 \
		--user-data-dir="$runtime_dir/profile-retry" \
		--no-sandbox \
		--no-zygote \
		--single-process \
		--screenshot="$output_path" \
		"$render_url" \
		>>"$log_path" 2>&1 || {
		echo "Chromium failed while rendering HTML." >&2
		tail -n 20 "$log_path" >&2 || true
		exit 1
		}
fi

if [[ ! -s "$output_path" ]]; then
	echo "Chromium did not produce a screenshot." >&2
	exit 1
fi
