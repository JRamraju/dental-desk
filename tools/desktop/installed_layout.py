"""Paths for the optional bundled runtime. Development remains unchanged."""
from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "runtime-manifest.json"
INSTALLED = MANIFEST.is_file()
PROFILE_NAME = "installed-profile" if INSTALLED else "private-development"
PYTHON = ROOT / "python" / "python.exe" if INSTALLED else ROOT / "backend" / ".venv" / "Scripts" / "python.exe"


def release_id():
    if not INSTALLED:
        raise RuntimeError("Not an installed runtime.")
    value = json.loads(MANIFEST.read_text(encoding="utf-8"))["release"]
    if not isinstance(value, str) or len(value) != 40 or any(c not in "0123456789abcdef" for c in value):
        raise RuntimeError("Invalid runtime release manifest.")
    return value


def installed_env(env):
    """Use only bundled native runtimes for application dependencies."""
    if not INSTALLED:
        return env
    env = dict(env)
    path = next((v for k, v in env.items() if k.upper() == "PATH"), "")
    env = {k: v for k, v in env.items() if k.upper() != "PATH"}
    env["PATH"] = os.pathsep.join([str(ROOT / "postgres" / "bin"),
                                  str(ROOT / "pango" / "bin"),
                                  str(ROOT / "node"), path])
    env["WEASYPRINT_DLL_DIRECTORIES"] = str(ROOT / "pango" / "bin")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env
