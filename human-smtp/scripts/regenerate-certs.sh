#!/usr/bin/env bash

set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
task_dir=$(cd "$script_dir/.." && pwd)
cert_dir="$task_dir/certs"
tmp_dir=$(mktemp -d)

cleanup() {
    rm -rf "$tmp_dir"
}

trap cleanup EXIT

umask 077

cat > "$tmp_dir/server.ext" <<'EOF'
[v3_server]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:10.77.1.38,IP:127.0.0.1,DNS:localhost,DNS:human-smtp
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF

openssl genrsa -out "$tmp_dir/ca.key" 2048 >/dev/null 2>&1
openssl req -x509 -new -key "$tmp_dir/ca.key" -sha256 -days 3650 \
    -out "$tmp_dir/ca.crt" -subj "/CN=Human SMTP CA" \
    -addext "basicConstraints=critical,CA:TRUE" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -addext "subjectKeyIdentifier=hash" >/dev/null 2>&1

openssl genrsa -out "$tmp_dir/server.rsa" 2048 >/dev/null 2>&1
openssl req -new -key "$tmp_dir/server.rsa" -out "$tmp_dir/server.csr" \
    -subj "/CN=10.77.1.38" >/dev/null 2>&1
openssl x509 -req -in "$tmp_dir/server.csr" -CA "$tmp_dir/ca.crt" -CAkey "$tmp_dir/ca.key" \
    -CAcreateserial -out "$tmp_dir/server.crt" -days 3650 -sha256 \
    -extfile "$tmp_dir/server.ext" -extensions v3_server >/dev/null 2>&1
openssl pkcs8 -topk8 -nocrypt -in "$tmp_dir/server.rsa" -out "$tmp_dir/server.key" >/dev/null 2>&1

install -m 600 "$tmp_dir/ca.key" "$cert_dir/ca.key"
install -m 644 "$tmp_dir/ca.crt" "$cert_dir/ca.crt"
install -m 600 "$tmp_dir/server.key" "$cert_dir/server.key"
install -m 644 "$tmp_dir/server.crt" "$cert_dir/server.crt"

echo "Regenerated human-smtp certificates in $cert_dir"
