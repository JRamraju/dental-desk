"""Entry point for the installed launcher; no pnpm, cargo or dev database."""
import os
from pathlib import Path
import sys

from installed_layout import INSTALLED, PROFILE_NAME, ROOT, installed_env
from private_postgres import execute, system_env


def main(exe, action, supervise, preflight):
    if not INSTALLED or action not in {"run", "upgrade", "backup", "verify", "restore-check",
                                      "auto-backup-on", "auto-backup-off"}:
        return 2
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return 2
    # Eliminate old development DB, Python/Node overrides and API credentials.
    env = installed_env(system_env())
    env["DENTAL_DESK_INSTALLED_EXE"] = str(Path(exe).resolve())
    os.environ.clear()
    os.environ.update(env)
    profile = Path(local) / "DentalDesk" / PROFILE_NAME
    if action == "run" and not profile.exists():
        preflight(private=True)
        result = execute("init", supervise, preflight)
        if result:
            return result
    return execute(action, supervise, preflight)
