"""Loader file `.env` sederhana tanpa dependensi tambahan."""

from __future__ import annotations

import os
from pathlib import Path


def load_env_file(env_path: Path | None = None) -> Path | None:
    """Muat pasangan KEY=VALUE dari `.env` ke `os.environ` tanpa menimpa env yang sudah ada."""
    target = env_path or (Path(__file__).resolve().parent / ".env")
    if not target.is_file():
        return None

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        # Buang tanda kutip luar jika cocok ("..." atau '...').
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        elif "#" in value:
            # Potong komentar inline jika nilai tidak dikutip.
            value = value.split(" #", 1)[0].strip()

        if value:
            os.environ.setdefault(key, value)

    return target
