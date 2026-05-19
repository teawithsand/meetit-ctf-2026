#!/bin/sh
set -eu

log() {
	printf '[gitea-secrets seed] %s\n' "$*" >&2
}

log_command_output() {
	label="$1"
	shift
	log "$label"
	"$@" | while IFS= read -r line || [ -n "$line" ]; do
		printf '[gitea-secrets seed] %s\n' "$line" >&2
	done
}

log_git_state() {
	log_command_output "git reflog follows" git reflog --date=iso
	log_command_output "git refs follow" git show-ref
	log_command_output "all git object hashes follow" git cat-file --batch-check='%(objectname) %(objecttype) %(objectsize)' --batch-all-objects
}

SEED_BACKUP_REPO_ZIP=/opt/setup/repo-backup.zip

temp_dir="$(mktemp -d)"
trap 'rm -rf "$temp_dir"' EXIT
log "created temporary workspace at $temp_dir"

mkdir -p "$temp_dir/repo"
cd "$temp_dir/repo"
log "initializing git repository on branch $BRANCH_NAME"

git init --initial-branch "$BRANCH_NAME"
git config user.email "$ADMIN_EMAIL"
git config user.name "Tiny Blog Maintainer"
git remote add origin "$REPO_PUSH_URL"

log "copying seed repository contents from $SEED_REPO_DIR"
find "$SEED_REPO_DIR" -mindepth 1 -maxdepth 1 ! -name .git ! -name blog -exec cp -a {} "$temp_dir/repo/" \;

git add -A
git commit -m "Initial import"
log "pushing initial import"
git push -u origin "$BRANCH_NAME"

cp "$SEED_BACKUP_REPO_ZIP" repo-backup.zip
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
git add repo-backup.zip config.yml
git commit -m "Add some configuration"
log "pushing backup-bearing commit"
git push origin "$BRANCH_NAME"

rm -f repo-backup.zip config.yml
git add -A
git commit -m "Refresh deployment defaults"
log "pushing cleanup commit"
git push origin "$BRANCH_NAME"
log_git_state
log "repository seeding complete"
