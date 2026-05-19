#!/usr/bin/env bash
set -euo pipefail

task_root="$(cd "$(dirname "$0")/.." && pwd)"
image_tag="${1:-boatctf/phishingsensei:latest}"
temp_input="$task_root/.render-input"
temp_output="$task_root/.render-output"
container_name="phishingsensei-target-$$"

cleanup() {
	rm -rf "$temp_input" "$temp_output"
}

trap cleanup EXIT

rm -rf "$temp_input" "$temp_output"
mkdir -p "$temp_input" "$temp_output"

cp "$task_root/organizer/target.html" "$temp_input/index.html"
cp "$task_root/organizer/target.css" "$temp_input/target.css"

docker build -t "$image_tag" "$task_root"
docker run --rm \
	-v "$temp_input:/input:ro" \
	-v "$temp_output:/output" \
	"$image_tag" render-html

cp "$temp_output/rendered.png" "$task_root/organizer/rendered.png"
