"""Opt-in Windows development cluster, separate from the existing clinic database.

This is not the final installer. Use matching installed PostgreSQL binaries.
No existing data directory or backend/.env is modified. No auto-upgrade on
normal launch. PostgreSQL is stopped with pg_ctl, never by process-name kill.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys

from installed_layout import INSTALLED, PROFILE_NAME, installed_env, release_id
from private_security import load_credentials, protect_profile, write_credentials
from private_backup import backup_due, create_backup, latest, restore_drill, verified_set

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PYTHON = ROOT / "python" / "python.exe" if INSTALLED else BACKEND / ".venv" / "Scripts" / "python.exe"
PORT = 55432
DB = "dental_desk_private"
OWNER = "dental_desk_app"
ADMIN = "dental_desk_cluster_admin"
BINARIES = ("initdb", "postgres", "pg_ctl", "psql", "pg_dump", "pg_restore")
# Start with system environment only; do not inherit an old DATABASE_URL,
# PGHOST, PGOPTIONS, application secrets, or third-party API credentials.
SYSTEM_KEYS = {
    "PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC",
    "TEMP", "TMP", "LOCALAPPDATA", "APPDATA", "USERPROFILE", "USERNAME",
    "USERDOMAIN", "HOMEDRIVE", "HOMEPATH", "PROGRAMFILES", "PROGRAMFILES(X86)",
    "PROGRAMW6432", "PROGRAMDATA", "ALLUSERSPROFILE", "OS",
    "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432", "NUMBER_OF_PROCESSORS",
    "WEASYPRINT_DLL_DIRECTORIES",
}


def system_env(source=None):
    source = os.environ if source is None else source
    return {key: value for key, value in source.items() if key.upper() in SYSTEM_KEYS}


def major_version(output: str) -> str:
    match = re.search(r"\bPostgreSQL\)\s+(\d+)", output)
    if not match:
        raise RuntimeError("Could not identify PostgreSQL binary major version.")
    return match.group(1)


def new_secrets():
    return {
        "format": 1,
        "admin_password": secrets.token_hex(32),
        "app_password": secrets.token_hex(32),
        "SECRET_KEY": secrets.token_hex(32),
        "BUDGET_PUBLIC_SECRET_KEY": secrets.token_hex(32),
        "AGENDA_PUBLIC_SECRET_KEY": secrets.token_hex(32),
        "APPOINTMENT_LINK_SECRET_KEY": secrets.token_hex(32),
        "MFA_ENCRYPTION_KEY": secrets.token_urlsafe(32) + "=",
    }


def validate_profile(config):
    if config.get("format") != 1:
        raise RuntimeError("Unknown private profile format.")
    for key in ("admin_password", "app_password", "SECRET_KEY",
                "BUDGET_PUBLIC_SECRET_KEY", "AGENDA_PUBLIC_SECRET_KEY",
                "APPOINTMENT_LINK_SECRET_KEY"):
        value = config.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise RuntimeError("Invalid or incomplete private profile credentials.")
    key = config.get("MFA_ENCRYPTION_KEY")
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}=", key):
        raise RuntimeError("Invalid private profile MFA key.")


def backend_environment(profile: Path, config: dict, bin_dir: Path):
    validate_profile(config)
    env = installed_env(system_env())
    env.update({
        "DENTAL_DESK_PRIVATE_PROFILE": "1",
        "DATABASE_URL": f"postgresql+asyncpg://{OWNER}:{config['app_password']}@127.0.0.1:{PORT}/{DB}",
        "ENVIRONMENT": "development",
        "STORAGE_BACKEND": "local",
        "STORAGE_LOCAL_PATH": str(profile / "storage"),
        "ALLOWED_ORIGINS": "http://127.0.0.1:3000",
        "EMAIL_ENABLED": "false",
        "EMAIL_PROVIDER": "console",
        "SENTRY_DSN": "",
        "DENTALPIN_FRONTEND_ROOT": str(profile / "frontend-state" if INSTALLED else FRONTEND),
        "DENTALPIN_MODULE_PKG_ROOT": str(BACKEND / "app" / "modules"),
        "DENTALPIN_MODULE_LAYERS_MOUNT": str(BACKEND / "app" / "modules"),
        "FORWARDED_ALLOW_IPS": "127.0.0.1,::1",
    })
    for key in ("SECRET_KEY", "BUDGET_PUBLIC_SECRET_KEY", "AGENDA_PUBLIC_SECRET_KEY",
                "APPOINTMENT_LINK_SECRET_KEY", "MFA_ENCRYPTION_KEY"):
        env[key] = config[key]
    path = next((v for k, v in env.items() if k.upper() == "PATH"), "")
    env = {k: v for k, v in env.items() if k.upper() != "PATH"}
    env["PATH"] = str(bin_dir) + os.pathsep + path
    env.setdefault("WEASYPRINT_DLL_DIRECTORIES", r"C:\msys64\ucrt64\bin")
    return env


def postgres_bin() -> Path:
    if INSTALLED:
        directory = ROOT / "postgres" / "bin"
    else:
        override = os.environ.get("DENTAL_DESK_PG_BIN")
        found = shutil.which("postgres.exe")
        if not override and not found:
            raise RuntimeError("Set DENTAL_DESK_PG_BIN to the installed PostgreSQL bin directory.")
        directory = Path(override).resolve() if override else Path(found).resolve().parent
    if not all((directory / f"{name}.exe").is_file() for name in BINARIES):
        raise RuntimeError("The selected PostgreSQL bin directory is incomplete.")
    return directory


def run_checked(args, *, env=None, timeout=120, input_text=None, cwd=None):
    # No shell, no credentials in arguments. Avoid logging command/env on failure.
    try:
        result = subprocess.run(
            [str(arg) for arg in args], env=env, cwd=cwd, input=input_text,
            text=True, timeout=timeout, check=False,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{Path(args[0]).name} timed out.") from None
    if result.returncode:
        raise RuntimeError(f"{Path(args[0]).name} failed (code {result.returncode}).")
    return result


def check_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", PORT))
        except OSError:
            raise RuntimeError(f"Private PostgreSQL port {PORT} is occupied; no process was stopped.") from None


@contextmanager
def profile_lock(parent: Path):
    import msvcrt
    parent.mkdir(parents=True, exist_ok=True)
    with (parent / (PROFILE_NAME + ".lock")).open("a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError("Another private-profile operation is running.") from None
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


class Cluster:
    def __init__(self, profile: Path, bin_dir: Path):
        self.profile = profile
        self.data = profile / "postgres-data"
        self.bin = bin_dir
        self.env = system_env()

    def exe(self, name):
        return self.bin / f"{name}.exe"

    def binary_major(self):
        output = subprocess.check_output([str(self.exe("postgres")), "--version"],
                                         env=self.env, text=True, timeout=15)
        return major_version(output)

    def status(self):
        result = subprocess.run(
            [str(self.exe("pg_ctl")), "-D", str(self.data), "status"],
            env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=15,
        )
        return result.returncode

    def check_version(self):
        if not (self.data / "PG_VERSION").is_file():
            raise RuntimeError("Private database directory is incomplete.")
        if (self.data / "PG_VERSION").read_text(encoding="ascii").strip() != self.binary_major():
            raise RuntimeError("PostgreSQL major version mismatch. Use the original binaries; do not reinitialize.")

    def initialize(self, config):
        if self.data.exists():
            raise RuntimeError("Refusing to initialize an existing data directory.")
        password_file = self.profile / "init-password.tmp"
        with password_file.open("x", encoding="ascii") as handle:
            handle.write(config["admin_password"] + "\n")
        try:
            run_checked([
                self.exe("initdb"), "-D", self.data, "-U", ADMIN,
                "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C",
                f"--pwfile={password_file}",
            ], env=self.env, timeout=180)
        finally:
            password_file.unlink(missing_ok=True)
        with (self.data / "postgresql.conf").open("a", encoding="ascii") as handle:
            handle.write(f"\n# Dental Desk private development cluster\nlisten_addresses = '127.0.0.1'\nport = {PORT}\npassword_encryption = 'scram-sha-256'\n")
        # Explicit host rules, no trust and no remote access.
        (self.data / "pg_hba.conf").write_text(
            "host all all 127.0.0.1/32 scram-sha-256\n",
            encoding="ascii",
        )

    def create_database(self, config):
        validate_profile(config)
        env = dict(self.env, PGPASSWORD=config["admin_password"], PGCONNECT_TIMEOUT="5")
        # Generated hex password is validated above; identifiers are constants.
        sql = (
            f"CREATE ROLE {OWNER} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
            f"PASSWORD '{config['app_password']}';\n"
            f"CREATE DATABASE {DB} OWNER {OWNER};\n"
            f"REVOKE CONNECT ON DATABASE {DB} FROM PUBLIC;\n"
        )
        run_checked([
            self.exe("psql"), "-X", "-w", "-h", "127.0.0.1", "-p", PORT,
            "-U", ADMIN, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-q",
        ], env=env, input_text=sql)

    def verify_database(self, config):
        env = dict(self.env, PGPASSWORD=config["app_password"], PGCONNECT_TIMEOUT="5")
        result = subprocess.check_output([
            str(self.exe("psql")), "-X", "-w", "-h", "127.0.0.1", "-p", str(PORT),
            "-U", OWNER, "-d", DB, "-At", "-c",
            "SELECT current_database(), current_user, rolsuper FROM pg_roles WHERE rolname = current_user",
        ], env=env, text=True, timeout=15).strip()
        if result != f"{DB}|{OWNER}|f":
            raise RuntimeError("Private database identity or role check failed.")

    @contextmanager
    def running(self):
        self.check_version()
        if self.status() != 3:
            raise RuntimeError("Private cluster is running or inaccessible. Inspect it before launching; no server was adopted.")
        check_port()
        attempted = False
        try:
            attempted = True
            run_checked([
                self.exe("pg_ctl"), "-D", self.data, "-l", self.profile / "postgres.log",
                "-w", "-t", 60, "-o", f"-h 127.0.0.1 -p {PORT}", "start",
            ], env=self.env, timeout=75)
            yield
        finally:
            if attempted:
                status = self.status()
                if status == 0:
                    print("Stopping the dedicated private PostgreSQL cluster...", flush=True)
                    run_checked([
                        self.exe("pg_ctl"), "-D", self.data,
                        "-m", "fast", "-w", "-t", 60, "stop",
                    ], env=self.env, timeout=75)
                    if self.status() != 3:
                        raise RuntimeError("Private PostgreSQL shutdown was not confirmed.")
                elif status != 3:
                    raise RuntimeError("Private PostgreSQL state unknown; inspect the dedicated cluster manually.")


def migrate(env, backup=False):
    if backup:
        run_checked([PYTHON, "-m", "app.cli", "db", "backup"], env=env, cwd=BACKEND, timeout=7200)
    run_checked([PYTHON, "-m", "app.cli", "db", "upgrade"], env=env, cwd=BACKEND, timeout=900)


def execute(action, supervise, preflight):
    try:
        if os.name != "nt" or action not in {"init", "run", "upgrade", "backup", "verify", "restore-check", "auto-backup-on", "auto-backup-off"}:
            raise RuntimeError("Use the supported Windows private profile commands.")
        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            raise RuntimeError("LOCALAPPDATA is not available.")
        parent = Path(local_app_data).resolve() / "DentalDesk"
        profile = parent / PROFILE_NAME
        ready_file = profile / "initialized"
        bin_dir = postgres_bin()
        with profile_lock(parent):
            if action == "init":
                # Refuse even partially initialized profiles. Never overwrite,
                # delete, move, or restore existing data automatically.
                check_port()
                profile.mkdir(exist_ok=False)
                protect_profile(profile, system_env())
                config = new_secrets()
                write_credentials(profile, config)
                (profile / "storage").mkdir()
                if INSTALLED:
                    (profile / "frontend-state").mkdir()
                cluster = Cluster(profile, bin_dir)
                cluster.initialize(config)
                with cluster.running():
                    cluster.create_database(config)
                    cluster.verify_database(config)
                    migrate(backend_environment(profile, config, bin_dir))
                if INSTALLED:
                    (profile / "installed-release").write_text(release_id(), encoding="ascii")
                ready_file.write_text("1\n", encoding="ascii")
                print("Private database initialized. No demo or patient data was copied.", flush=True)
                return 0

            if not ready_file.is_file() or ready_file.read_text(encoding="ascii").strip() != "1":
                raise RuntimeError("Private profile is not fully initialized. Do not reset an incomplete cluster.")
            if INSTALLED and action == "run":
                recorded = profile / "installed-release"
                if not recorded.is_file() or recorded.read_text(encoding="ascii") != release_id():
                    raise RuntimeError("Installed code changed. Run the installed application with --upgrade after reviewing the backup and release.")
            cluster = Cluster(profile, bin_dir)
            if cluster.status() != 3:
                raise RuntimeError("Stop the dedicated private cluster before maintenance or launch.")
            protect_profile(profile, system_env(), existing_plaintext=(profile / "profile.json").exists())
            config = load_credentials(profile, validate_profile)
            marker = profile / "auto-backup-enabled"
            if action == "auto-backup-on":
                with marker.open("a", encoding="ascii"):
                    pass
                print("Daily backup on next launch enabled.")
                return 0
            if action == "auto-backup-off":
                marker.unlink(missing_ok=True)
                print("Automatic backup disabled; existing backups retained.")
                return 0
            if action == "verify":
                candidate = latest(profile)
                if candidate is None:
                    raise RuntimeError("No completed private backup set exists.")
                verified_set(candidate)
                run_checked([cluster.exe("pg_restore"), "--list", candidate / "database.dump"],
                            env=cluster.env, timeout=120)
                print(f"Backup integrity checked: {candidate.name}")
                return 0
            if action == "run":
                preflight(private=True)
            env = backend_environment(profile, config, bin_dir)
            with cluster.running():
                cluster.verify_database(config)
                if action in {"backup", "upgrade"} or (action == "run" and marker.is_file() and backup_due(profile)):
                    create_backup(profile, cluster, config, env, PYTHON, BACKEND, run_checked)
                    if action == "backup":
                        return 0
                if action == "upgrade":
                    migrate(env)
                    if INSTALLED:
                        (profile / "installed-release").write_text(release_id(), encoding="ascii")
                    print("Private profile backup and module-aware upgrade completed.", flush=True)
                    return 0
                if action == "restore-check":
                    candidate = latest(profile)
                    if candidate is None:
                        raise RuntimeError("No completed private backup set exists.")
                    restore_drill(profile, cluster, config, candidate, run_checked, ADMIN, OWNER, PORT)
                    return 0
                # The original supervisor owns FastAPI/Nuxt/Tauri only.
                # Credentials are passed to the backend worker, not the frontend.
                return supervise(backend_env=env)
    except KeyboardInterrupt:
        print("Private profile operation interrupted.", flush=True)
        return 130
    except Exception as exc:
        # Do not print exception representations that could contain a DSN.
        if isinstance(exc, RuntimeError):
            print(f"Private profile error: {exc}", file=sys.stderr)
        else:
            print(f"Private profile operation failed ({type(exc).__name__}). Inspect local service logs.", file=sys.stderr)
        return 1
