#!/bin/sh
set -eu

mkdir -p /run/sshd
rm -f /flag /opt/box2-flag 2>/dev/null || true
ssh-keygen -A >/dev/null 2>&1
/usr/sbin/sshd

exec /app/bin/loopback-liaison
