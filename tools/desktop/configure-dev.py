"""Create a local-only Dental Desk development .env, never overwrite existing settings."""
from getpass import getpass
import json
import os
from pathlib import Path
import secrets
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
MODULES = BACKEND / "app" / "modules"
TARGET = BACKEND / ".env"


def main():
    if not (BACKEND / "pyproject.toml").is_file():
        raise SystemExit("Import DentalPin before configuring the backend.")
    if TARGET.exists():
        raise SystemExit("backend/.env already exists; not overwriting it.")
    password = getpass("Password for PostgreSQL role dental_desk_dev: ")
    if not password:
        raise SystemExit("A non-empty database password is required.")
    if not os.getenv("LOCALAPPDATA"):
        raise SystemExit("Run this setup on Windows with LOCALAPPDATA available.")
    storage = Path(os.environ["LOCALAPPDATA"]) / "DentalDesk" / "development" / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    values = {
        "DATABASE_URL": "postgresql+asyncpg://dental_desk_dev:"
        + quote(password, safe="")
        + "@127.0.0.1:5432/dental_desk_dev",
        "SECRET_KEY": secrets.token_hex(32),
        "BUDGET_PUBLIC_SECRET_KEY": secrets.token_hex(32),
        "AGENDA_PUBLIC_SECRET_KEY": secrets.token_hex(32),
        "MFA_ENCRYPTION_KEY": secrets.token_urlsafe(32) + "=",
        "ENVIRONMENT": "development",
        "ALLOWED_ORIGINS": "http://127.0.0.1:3000",
        "STORAGE_BACKEND": "local",
        "STORAGE_LOCAL_PATH": storage.as_posix(),
        "EMAIL_ENABLED": "false",
        "EMAIL_PROVIDER": "console",
        "DENTALPIN_FRONTEND_ROOT": FRONTEND.as_posix(),
        "DENTALPIN_MODULE_PKG_ROOT": MODULES.as_posix(),
        "DENTALPIN_MODULE_LAYERS_MOUNT": MODULES.as_posix(),
    }
    with TARGET.open("x", encoding="utf-8", newline="\n") as handle:
        for key, value in values.items():
            handle.write(f"{key}={json.dumps(value, ensure_ascii=False)}\n")
    print("Created backend/.env (keep it private). Development storage is outside the repository.")


if __name__ == "__main__":
    main()
