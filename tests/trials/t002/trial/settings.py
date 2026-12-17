"""Settings of trial T-002, read from the environment, or from deploy/compose/.env (passwords) and
deploy/compose/trial-t002.env (the host ports of the trial's own stack), the second winning.

Passwords are read here and passed to drivers only; they are never printed, logged or written to a
result file.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
ENV_FILES = [REPO / "deploy" / "compose" / ".env", REPO / "deploy" / "compose" / "trial-t002.env"]
RESULTS = Path(__file__).resolve().parents[1] / "results"

READER = "ontaix_reader"
TRINO_USER = "t002"


class MissingSetting(RuntimeError):
    """A setting is neither in the environment nor in deploy/compose/.env."""


def setting(name: str, default: str | None = None) -> str:
    value = os.environ.get(name) or _env_file().get(name) or default
    if value is None:
        raise MissingSetting(f"{name} is not set in the environment or in the env files of deploy/compose")
    return value


def trino_port() -> int:
    return int(setting("T002_TRINO_HOST_PORT", "18080"))


def trino_address() -> str:
    """The address of the trial's Trino on the network of the data sources, as the sources see it."""
    container = setting("T002_TRINO_CONTAINER", "ontaix-t002-trino-1")
    template = "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}"
    out = subprocess.run(
        ["docker", "inspect", container, "--format", template], capture_output=True, text=True, check=True
    ).stdout.split()
    return out[0]


def pg_port() -> int:
    return int(setting("REFDATA_PG_HOST_PORT", "15432"))


def mssql_port() -> int:
    return int(setting("REFDATA_MSSQL_HOST_PORT", "11433"))


def mysql_port() -> int:
    return int(setting("REFDATA_MYSQL_HOST_PORT", "13306"))


def _env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    for path in ENV_FILES:
        if path.exists():
            for line in path.read_text("utf-8").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, _, value = line.partition("=")
                    values[key.strip()] = value.strip()
    return values
