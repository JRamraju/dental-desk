"""Offline private-profile backup sets and non-destructive restore drills."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
import uuid

from private_security import check_tree, reject_link

BACKUP_NAME = re.compile(r"^\d{8}T\d{6}Z-[a-f0-9]{12}$")
RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
            *{f"COM{i}" for i in range(1, 10)}, *{f"LPT{i}" for i in range(1, 10)}}


def sha256(path):
    reject_link(path)
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def safe_parts(name: str):
    # Archive paths use POSIX syntax; reject Windows-specific aliases too.
    if not name or name.startswith("/") or "\\" in name:
        raise RuntimeError("Unsafe storage archive path.")
    parts = name.rstrip("/").split("/")
    for part in parts:
        if (not part or part in {".", ".."} or part.endswith((" ", "."))
                or any(ord(c) < 32 or c in '<>:"|?*' for c in part)
                or part.split(".")[0].upper() in RESERVED):
            raise RuntimeError("Unsafe storage archive path.")
    return PurePosixPath(*parts).parts


def inspect_archive(archive: Path):
    seen = set()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            parts = safe_parts(member.name)
            key = "/".join(parts).casefold()
            if key in seen or not (member.isfile() or member.isdir()):
                raise RuntimeError("Duplicate archive path or unsupported entry.")
            seen.add(key)


def extract_storage(archive: Path, destination: Path):
    inspect_archive(archive)
    destination.mkdir(exist_ok=False)
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            target = destination.joinpath(*safe_parts(member.name))
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, target.open("xb") as out:
                    shutil.copyfileobj(source, out)


def verified_set(directory: Path):
    reject_link(directory)
    manifest_file = directory / "manifest.json"
    reject_link(manifest_file)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if manifest.get("format") != 1 or set(manifest.get("files", {})) != {
        "database.dump", "storage.tar.gz", "profile.dpapi"
    }:
        raise RuntimeError("Invalid backup manifest.")
    for name, digest in manifest["files"].items():
        path = directory / name
        if not isinstance(digest, str) or sha256(path) != digest:
            raise RuntimeError("Backup checksum mismatch.")
    inspect_archive(directory / "storage.tar.gz")
    return manifest


def latest(profile: Path):
    root = profile / "backup-sets"
    if not root.exists():
        return None
    reject_link(root)
    candidates = sorted(
        (p for p in root.iterdir() if BACKUP_NAME.fullmatch(p.name)
         and p.is_dir() and (p / "manifest.json").is_file()),
        reverse=True,
    )
    return candidates[0] if candidates else None


def backup_due(profile: Path):
    last = latest(profile)
    if last is None:
        return True
    # Manifest created only after all files were written and checked.
    reject_link(last)
    manifest = last / "manifest.json"
    reject_link(manifest)
    return datetime.now(UTC) - datetime.fromtimestamp(manifest.stat().st_mtime, UTC) >= timedelta(days=1)


def create_backup(profile, cluster, config, env, python, backend, run_checked):
    storage = profile / "storage"
    check_tree(storage)
    root = profile / "backup-sets"
    root.mkdir(exist_ok=True)
    reject_link(root)
    name = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]
    directory = root / name
    directory.mkdir(exist_ok=False)
    # Original CLI archives the stopped application's DB and storage together.
    # New directory for every backup; no cross-set pruning.
    run_checked([python, "-m", "app.cli", "db", "backup", "--out-dir", directory],
                env=env, cwd=backend, timeout=7200)
    dumps = list(directory.glob("full_*.dump"))
    archives = list(directory.glob("storage_*.tar.gz"))
    if len(dumps) != 1 or len(archives) != 1:
        raise RuntimeError("Backup did not produce exactly one DB dump and one storage archive.")
    dumps[0].rename(directory / "database.dump")
    archives[0].rename(directory / "storage.tar.gz")
    source = profile / "profile.dpapi"
    reject_link(source)
    shutil.copyfile(source, directory / "profile.dpapi")
    run_checked([cluster.exe("pg_restore"), "--list", directory / "database.dump"],
                env=cluster.env, timeout=120)
    inspect_archive(directory / "storage.tar.gz")
    manifest = {
        "format": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "postgres_major": cluster.binary_major(),
        "files": {n: sha256(directory / n) for n in
                  ("database.dump", "storage.tar.gz", "profile.dpapi")},
    }
    # Atomic manifest publication: incomplete sets are never advertised.
    temp = directory / "manifest.tmp"
    temp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    temp.rename(directory / "manifest.json")
    verified_set(directory)
    print(f"Private backup verified: {name}", flush=True)
    return directory


def restore_drill(profile, cluster, config, backup, run_checked, admin, owner, port):
    manifest = verified_set(backup)
    if manifest["postgres_major"] != cluster.binary_major():
        raise RuntimeError("Use the matching PostgreSQL major version for this restore drill.")
    # New uniquely named DB, never --clean, never restore into live DB.
    name = "dd_recovery_" + uuid.uuid4().hex[:16]
    recovery = profile / "recovery"
    recovery.mkdir(exist_ok=True)
    reject_link(recovery)
    directory = recovery / name
    directory.mkdir(exist_ok=False)
    extract_storage(backup / "storage.tar.gz", directory / "storage")
    shutil.copyfile(backup / "profile.dpapi", directory / "profile.dpapi")
    admin_env = dict(cluster.env, PGPASSWORD=config["admin_password"], PGCONNECT_TIMEOUT="5")
    app_env = dict(cluster.env, PGPASSWORD=config["app_password"], PGCONNECT_TIMEOUT="5")
    run_checked([cluster.exe("psql"), "-X", "-w", "-h", "127.0.0.1", "-p", port,
                 "-U", admin, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c",
                 f"CREATE DATABASE {name} OWNER {owner} TEMPLATE template0"],
                env=admin_env)
    run_checked([cluster.exe("pg_restore"), "--no-owner", "--no-privileges",
                 "--exit-on-error", "--single-transaction", "-h", "127.0.0.1",
                 "-p", port, "-U", owner, "-d", name, backup / "database.dump"],
                env=app_env, timeout=3600)
    (directory / "restored.json").write_text(json.dumps({
        "database": name, "backup": backup.name, "status": "restore-drill-only",
    }), encoding="utf-8")
    print(f"Restore drill completed into separate database {name}. Live DB unchanged.", flush=True)
