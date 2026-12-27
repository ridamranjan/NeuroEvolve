"""Deterministic package identity and separately collected execution evidence."""

import hashlib
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np

PACKAGE = Path(__file__).resolve().parents[1]
PROTOCOL = 1


def fingerprint(root: Path = PACKAGE) -> str:
    h = hashlib.sha256()
    for path in sorted(root.rglob("*.py"), key=lambda p: p.relative_to(root).as_posix()):
        for part in (path.relative_to(root).as_posix(), path.read_text(encoding="utf8")):
            raw = part.encode()
            h.update(len(raw).to_bytes(8, "big"))
            h.update(raw)
    return h.hexdigest()


def software() -> dict:
    try:
        application = version("neuroevolve")
    except PackageNotFoundError:
        application = "unknown"
    return {
        "neuroevolve": application,
        "protocol": PROTOCOL,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "source": fingerprint(),
    }


SOFTWARE = software()


def execution() -> dict:
    root = PACKAGE.parents[1]
    info = {
        "utc": datetime.now(UTC).isoformat(),
        "platform": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "revision": None,
        "dirty": None,
        "software": SOFTWARE,
    }
    if (root / ".git").exists():

        def git(*args: str) -> str:
            return (
                subprocess.check_output(
                    ["git", *args], cwd=root, stderr=subprocess.DEVNULL, timeout=5
                )
                .decode()
                .strip()
            )

        try:
            info.update(revision=git("rev-parse", "HEAD"), dirty=bool(git("status", "--porcelain")))
        except (OSError, subprocess.SubprocessError, UnicodeError):
            pass
    return info
