#!/usr/bin/env python3

import io
import json
import re
import sys
import tarfile
import urllib.parse
from pathlib import Path

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
LINK_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def load_config() -> dict:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_text(session: requests.Session, url: str) -> str:
    response = session.get(url, timeout=10)
    response.raise_for_status()
    return response.text


def discover_png_url(session: requests.Session, base_url: str) -> str:
    print("[1/5] Opening the public landing page to discover the PNG download.")
    html = fetch_text(session, f"{base_url}/")
    for path in LINK_RE.findall(html):
        if path.lower().endswith(".png"):
            url = urllib.parse.urljoin(f"{base_url}/", path)
            print(f"      Discovered PNG URL: {url}")
            return url
    raise AssertionError("png link not found on landing page")


def fetch_png(session: requests.Session, png_url: str) -> bytes:
    print("[2/5] Downloading the published PNG artifact.")
    response = session.get(png_url, timeout=10)
    response.raise_for_status()
    return response.content


def find_png_end(blob: bytes) -> int:
    if not blob.startswith(PNG_SIGNATURE):
        raise AssertionError("downloaded file is not a PNG")

    offset = len(PNG_SIGNATURE)
    while True:
        if offset + 12 > len(blob):
            raise AssertionError("png ended before an IEND chunk was found")
        length = int.from_bytes(blob[offset:offset + 4], "big")
        chunk_type = blob[offset + 4:offset + 8]
        chunk_end = offset + 12 + length
        if chunk_end > len(blob):
            raise AssertionError("png chunk extends past end of file")
        if chunk_type == b"IEND":
            return chunk_end
        offset = chunk_end


def extract_appended_tar(blob: bytes) -> bytes:
    print("[3/5] Parsing PNG chunks to locate bytes that appear after IEND.")
    png_end = find_png_end(blob)
    appended = blob[png_end:]
    if not appended:
        raise AssertionError("no data found after PNG IEND chunk")
    print(f"      Found {len(appended)} appended bytes after the PNG terminator.")
    return appended


def extract_flag_from_tar(tar_blob: bytes) -> str:
    print("[4/5] Opening the appended bytes as a tar archive and reading its files.")
    with tarfile.open(fileobj=io.BytesIO(tar_blob), mode="r:") as archive:
        for member in archive.getmembers():
            if not member.isfile():
                continue
            extracted = archive.extractfile(member)
            if extracted is None:
                continue
            text = extracted.read().decode("utf-8", errors="ignore")
            match = FLAG_RE.search(text)
            if match is not None:
                print(f"      Located flag content inside archive member: {member.name}")
                return match.group(0)
    raise AssertionError("flag not found in appended tar archive")


def main() -> int:
    config = load_config()

    try:
        with requests.Session() as session:
            png_url = discover_png_url(session, config["base_url"])
            png_blob = fetch_png(session, png_url)
            tar_blob = extract_appended_tar(png_blob)
            flag = extract_flag_from_tar(tar_blob)
    except (KeyError, OSError, ValueError, AssertionError, requests.RequestException, tarfile.TarError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print("[5/5] Recovered the flag from the appended archive payload.")
    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
