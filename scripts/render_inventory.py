#!/usr/bin/env python3
"""Render temporary Ansible inventory from env-provided hosts."""

from __future__ import annotations

import json
import os
from pathlib import Path


def main() -> None:
    hosts_raw = os.getenv("TARGET_HOSTS_JSON", "").strip()
    inventory_path = os.getenv("TARGET_INVENTORY_PATH", "inventory/generated_hosts.yml")

    if not hosts_raw:
        raise SystemExit("TARGET_HOSTS_JSON is empty")

    try:
        hosts = json.loads(hosts_raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"TARGET_HOSTS_JSON must be valid JSON: {exc}") from exc

    if not isinstance(hosts, list) or not hosts:
        raise SystemExit("TARGET_HOSTS_JSON must be a non-empty JSON array")

    rendered_hosts = {}
    for item in hosts:
        if isinstance(item, str):
            rendered_hosts[item] = {}
            continue
        if isinstance(item, dict):
            name = item.get("name")
            if not isinstance(name, str) or not name:
                raise SystemExit("Each host object must include non-empty 'name'")
            vars_payload = item.get("vars", {})
            if not isinstance(vars_payload, dict):
                raise SystemExit("'vars' must be an object for host entries")
            rendered_hosts[name] = vars_payload
            continue
        raise SystemExit("Each host entry must be string or object")

    output = Path(inventory_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        "all:",
        "  children:",
        "    observability:",
        "      hosts:",
    ]
    for host_name, host_vars in rendered_hosts.items():
        lines.append(f"        {host_name}:")
        if host_vars:
            for key, value in host_vars.items():
                lines.append(f"          {key}: {json.dumps(value)}")
        else:
            lines.append("          {}")

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
