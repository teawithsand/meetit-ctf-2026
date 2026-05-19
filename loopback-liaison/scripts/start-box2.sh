#!/bin/sh
set -eu

: "${FINAL_FLAG:?missing FINAL_FLAG}"

mkdir -p /var/www/box2/storage
printf '%s\n' "$FINAL_FLAG" > /flag
chmod 444 /flag

if [ ! -f /var/www/box2/storage/audit-log.php ]; then
  cat > /var/www/box2/storage/audit-log.php <<'EOF'
Loopback diagnostics feed initialized.
EOF
fi

chown -R www-data:www-data /var/www/box2/storage

exec apachectl -D FOREGROUND
