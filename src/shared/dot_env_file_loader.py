"""Stateless utility parsing .env configuration files into environment variables."""

from __future__ import annotations

import os
from pathlib import Path


def load_dot_env(
    dotenv_path: Path | str | None = None,
    override: bool = False,
) -> dict[str, str]:
    """Parse key-value pairs from a .env file and optionally populate os.environ.

    Args:
        dotenv_path: Optional path to .env file. If None, searches project root.
        override: If True, existing os.environ variables will be overwritten.
                  If False, existing os.environ variables take precedence.

    Returns:
        Dictionary of parsed key-value pairs.
    """
    if dotenv_path is None:
        # Resolve repository root from file location
        repo_root = Path(__file__).resolve().parent.parent.parent
        target_path = repo_root / ".env"
    else:
        target_path = Path(dotenv_path)

    if not target_path.is_file():
        return {}

    parsed_vars: dict[str, str] = {}

    try:
        content = target_path.read_text(encoding="utf-8")
    except Exception:
        return {}

    for raw_line in content.splitlines():
        line = raw_line.strip()
        # Skip empty lines and comment lines
        if not line or line.startswith("#"):
            continue

        # Strip optional leading 'export '
        if line.startswith("export "):
            line = line[7:].strip()

        # Split at first '=' sign
        if "=" not in line:
            continue

        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()

        if not key:
            continue

        # Handle quoted values
        if len(value) >= 2 and (
            (value.startswith('"') and value.endswith('"'))
            or (value.startswith("'") and value.endswith("'"))
        ):
            value = value[1:-1]
        else:
            # Strip inline comments for unquoted values if separated by whitespace
            if " #" in value:
                value = value.split(" #", 1)[0].rstrip()

        parsed_vars[key] = value

        if override or key not in os.environ:
            os.environ[key] = value

    return parsed_vars
