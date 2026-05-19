#!/usr/bin/env bash
set -euo pipefail

task_root="$(cd "$(dirname "$0")/.." && pwd)"
image_tag="${1:-boatctf/phishingsensei:latest}"
output_path="$task_root/downloads/verifier-image.tar.gz"

docker build -t "$image_tag" "$task_root"
docker save "$image_tag" | gzip -n > "$output_path"
