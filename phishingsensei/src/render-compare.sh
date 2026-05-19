#!/usr/bin/env bash
set -euo pipefail

html_path="${1:-}"
output_dir="${2:-}"
target_path="${3:-/app/artifacts/target.png}"

if [[ -z "$html_path" || -z "$output_dir" ]]; then
	printf '%s\n' '{"success": false, "error": "Usage: render-compare.sh <html_path> <output_dir> [target_path]"}'
	exit 1
fi

rendered_path="$output_dir/rendered.png"
diff_path="$output_dir/diff.png"

if [[ ! -f "$target_path" ]]; then
	printf '%s\n' '{"success": false, "error": "Reference image is unavailable."}'
	exit 1
fi

if ! render_error="$(/app/render-html.sh "$html_path" "$rendered_path" 2>&1)"; then
	render_error="${render_error//$'\n'/ }"
	render_error="${render_error//\"/\\\"}"
	printf '{"success":false,"error":"%s"}\n' "$render_error"
	exit 1
fi

mse_raw="$(compare -metric MSE "$rendered_path" "$target_path" null: 2>&1 || true)"
ae_raw="$(compare -metric AE "$rendered_path" "$target_path" "$diff_path" 2>&1 || true)"

mse="$(printf '%s' "$mse_raw" | awk '{print $1}')"
different_pixels="$(printf '%s' "$ae_raw" | awk '{ if ($1 == "") { print "-1" } else { printf "%.0f", $1 } }')"

if [[ -z "$mse" ]]; then
	mse="1e999"
fi

if [[ -z "$different_pixels" ]]; then
	different_pixels="-1"
fi

success="false"
if [[ "$different_pixels" =~ ^[0-9]+$ ]] && [[ "$mse" != "1e999" ]]; then
	success="true"
fi

printf '{"success":%s,"mse":%s,"different_pixels":%s,"rendered_png":"%s","diff_png":"%s"}\n' \
	"$success" \
	"$mse" \
	"$different_pixels" \
	"$rendered_path" \
	"$diff_path"

if [[ "$success" == "true" ]]; then
	exit 0
fi

exit 1
