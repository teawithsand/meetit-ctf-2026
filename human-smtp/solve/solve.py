#!/usr/bin/env python3

import json
import re
import socket
import ssl
import sys
import urllib.request
from pathlib import Path


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
CAPTCHA_RE = re.compile(r"Human check: what is (\d+) \+ (\d+)\?")


def load_config() -> dict[str, object]:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    return json.loads(config_path.read_text(encoding="utf-8"))


def fetch_landing_page(url: str) -> str:
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.read().decode("utf-8", errors="replace")


def recv_until(sock: socket.socket, marker: bytes) -> bytes:
    data = bytearray()
    while marker not in data:
        chunk = sock.recv(4096)
        if not chunk:
            raise OSError("connection closed before expected prompt")
        data.extend(chunk)
    return bytes(data)


def read_smtp_response(file_obj) -> tuple[int, list[str]]:
    line = file_obj.readline()
    if not line:
        raise OSError("unexpected EOF while reading SMTP response")
    text = line.decode("utf-8", errors="replace").rstrip("\r\n")
    if len(text) < 3 or not text[:3].isdigit():
        raise ValueError(f"invalid SMTP response: {text!r}")
    code = int(text[:3])
    lines = [text]
    while len(text) > 3 and text[3] == "-":
        line = file_obj.readline()
        if not line:
            raise OSError("unexpected EOF in multiline SMTP response")
        text = line.decode("utf-8", errors="replace").rstrip("\r\n")
        lines.append(text)
    return code, lines


def send_line(sock: socket.socket, line: str) -> None:
    sock.sendall(line.encode("utf-8") + b"\r\n")


def solve_captcha(sock: socket.socket) -> None:
    prompt = recv_until(sock, b"Answer: ")
    match = CAPTCHA_RE.search(prompt.decode("utf-8", errors="replace"))
    if match is None:
        raise AssertionError("captcha prompt not found")
    answer = int(match.group(1)) + int(match.group(2))
    send_line(sock, str(answer))


def run_smtp_flow(host: str, port: int) -> str:
    ca_path = Path(__file__).resolve().parent.parent / "certs" / "ca.crt"
    context = ssl.create_default_context(cafile=str(ca_path))

    with socket.create_connection((host, port), timeout=10) as sock:
        sock.settimeout(10)
        solve_captcha(sock)

        plain_file = sock.makefile("rb")

        ok_line = plain_file.readline().decode("utf-8", errors="replace").strip()
        if ok_line != "OK. Handing connection to SMTP service.":
            raise AssertionError(f"unexpected CAPTCHA success line: {ok_line!r}")

        code, banner = read_smtp_response(plain_file)
        if code != 220:
            raise AssertionError(f"unexpected SMTP banner: {banner!r}")

        send_line(sock, "EHLO localhost")
        code, ehlo = read_smtp_response(plain_file)
        if code != 250:
            raise AssertionError(f"EHLO failed: {ehlo!r}")
        if not any("STARTTLS" in line for line in ehlo):
            raise AssertionError("server did not advertise STARTTLS")

        send_line(sock, "STARTTLS")
        code, starttls = read_smtp_response(plain_file)
        if code != 220:
            raise AssertionError(f"STARTTLS failed: {starttls!r}")

        tls_sock = context.wrap_socket(sock, server_hostname=host)
        tls_file = tls_sock.makefile("rb")

        send_line(tls_sock, "EHLO localhost")
        code, ehlo_tls = read_smtp_response(tls_file)
        if code != 250:
            raise AssertionError(f"EHLO after STARTTLS failed: {ehlo_tls!r}")

        send_line(tls_sock, "MAIL FROM:<solver@example.net>")
        code, mail_resp = read_smtp_response(tls_file)
        if code != 250:
            raise AssertionError(f"MAIL failed: {mail_resp!r}")

        send_line(tls_sock, f"RCPT TO:<postmaster@{host}>")
        code, rcpt_resp = read_smtp_response(tls_file)
        if code != 250:
            raise AssertionError(f"RCPT failed: {rcpt_resp!r}")

        send_line(tls_sock, "DATA")
        code, data_resp = read_smtp_response(tls_file)
        if code != 354:
            raise AssertionError(f"DATA failed: {data_resp!r}")

        message = (
            "From: solver@example.net\r\n"
            f"To: postmaster@{host}\r\n"
            "Subject: hello\r\n"
            "\r\n"
            "hello from a human\r\n"
            ".\r\n"
        )
        tls_sock.sendall(message.encode("utf-8"))

        code, final_resp = read_smtp_response(tls_file)
        if code != 250:
            raise AssertionError(f"final SMTP response failed: {final_resp!r}")

        send_line(tls_sock, "QUIT")
        read_smtp_response(tls_file)

    joined = "\n".join(final_resp)
    match = FLAG_RE.search(joined)
    if match is None:
        raise AssertionError("flag not found in SMTP acceptance response")
    return match.group(0)


def main() -> int:
    config = load_config()

    try:
        page = fetch_landing_page(str(config["http_url"]))
        expected_text = [
            "This is an SMTP server for humans.",
            "Before the server will talk SMTP, you must pass a human check.",
            "STARTTLS is required before mail can be accepted.",
        ]
        for phrase in expected_text:
            if phrase not in page:
                raise AssertionError(f"landing page missing phrase: {phrase}")

        flag = run_smtp_flow(str(config["smtp_host"]), int(config["smtp_port"]))
    except (AssertionError, KeyError, OSError, ValueError, ssl.SSLError, urllib.error.URLError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
