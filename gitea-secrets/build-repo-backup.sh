#!/bin/sh
set -eu

SRC_REPO_DIR=${SRC_REPO_DIR:-/src/repo}
FLAG_PATH=${FLAG_PATH:-/src/flag.txt}
OUTPUT_DIR=${OUTPUT_DIR:-/out}

temp_dir="$(mktemp -d)"
trap 'rm -rf "$temp_dir"' EXIT

backup_dir="$temp_dir/repo-backup"
mkdir -p "$backup_dir"
cd "$backup_dir"

git init --initial-branch main
git config user.email maintainer@tinyblog.local
git config user.name "Tiny Blog Maintainer"

find "$SRC_REPO_DIR" -mindepth 1 -maxdepth 1 ! -name .git ! -name blog -exec cp -a {} "$backup_dir/" \;

git add -A
git commit -m "Initial import"

cp "$FLAG_PATH" secret.xtt
cat > config.yml <<'EOF'
site:
	title: Tiny Blog
	theme: paper
	posts_per_page: 8

features:
	comments: false
	rss: true
	related_posts: true

deploy:
	environment: production
	cache_ttl_seconds: 300
EOF

git add secret.xtt config.yml
git commit -m "Add some configuration"

git reset --hard HEAD^
git commit --allow-empty -m "Refresh deployment defaults"

mkdir -p "$OUTPUT_DIR"
cd "$temp_dir"
zip -qr "$OUTPUT_DIR/repo-backup.zip" repo-backup
