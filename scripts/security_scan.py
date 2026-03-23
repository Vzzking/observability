#!/usr/bin/env python3
"""Block obvious sensitive data in committed files."""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys

PRIVATE_IPV4_RE = re.compile(
    r"\b(?:10\.(?:\d{1,3}\.){2}\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"
)
PASSWORD_ASSIGN_RE = re.compile(r"(?i)\b(pass(word)?|token|secret|api[_-]?key)\b\s*[:=]\s*['\"]?[^'\"]+['\"]?")
DNS_RE = re.compile(r"\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b")

SAFE_PLACEHOLDERS = {
    "example.com",
    "example.local",
    "changeme",
    "placeholder",
}
SAFE_TLDS = {"yml", "yaml", "json", "md", "py", "sh", "txt", "cfg"}


def tracked_files() -> list[pathlib.Path]:
    result = subprocess.run(
        ["git", "ls-files"],
        check=True,
        capture_output=True,
        text=True,
    )
    files = []
    for file_name in result.stdout.splitlines():
        path = pathlib.Path(file_name)
        if path.is_file():
            files.append(path)
    return files


def scan_file(path: pathlib.Path) -> list[str]:
    if ".git" in path.parts:
        return []
    if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}:
        return []

    content = path.read_text(encoding="utf-8", errors="ignore")
    errors: list[str] = []

    for line_number, line in enumerate(content.splitlines(), start=1):
        if "http://" in line or "https://" in line:
            continue
        if PRIVATE_IPV4_RE.search(line):
            errors.append(f"{path}:{line_number}: private IPv4 detected")
        if PASSWORD_ASSIGN_RE.search(line) and "secrets." not in line and "{{" not in line:
            errors.append(f"{path}:{line_number}: possible hardcoded credential")
        dns_matches = DNS_RE.findall(line)
        for match in dns_matches:
            tld = match.rsplit(".", 1)[-1].lower()
            if tld in SAFE_TLDS:
                continue
            if match.lower() not in SAFE_PLACEHOLDERS and "localhost" not in match.lower():
                errors.append(f"{path}:{line_number}: possible hardcoded DNS name '{match}'")

    return errors


def main() -> int:
    findings: list[str] = []
    for path in tracked_files():
        findings.extend(scan_file(path))

    if findings:
        print("Security scan failed. Potential sensitive data found:")
        for item in findings:
            print(f"- {item}")
        return 1

    print("Security scan passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
