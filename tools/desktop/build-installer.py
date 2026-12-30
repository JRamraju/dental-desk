"""Build Windows x64 candidate from reviewed runtime inputs and committed source.

No download of opaque installers, no copying a machine's venv or PostgreSQL
data directory. Operator supplies redistribution-reviewed standalone binaries.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
TAURI = FRONTEND / "src-tauri"
STAGE = TAURI / "installer-stage"
PARTS = ("python", "node", "postgres", "pango", "notices")


def run(args, cwd=ROOT, env=None):
    subprocess.run([str(x) for x in args], cwd=cwd, env=env, check=True)


def output(args, cwd=ROOT):
    return subprocess.check_output([str(x) for x in args], cwd=cwd, text=True).strip()


def inventory(directory):
    info = directory.lstat()
    if (not stat.S_ISDIR(info.st_mode) or directory.is_symlink()
            or getattr(info, "st_file_attributes", 0) & 0x400):
        raise RuntimeError("Runtime root must be an ordinary directory.")
    result = {}
    for parent, dirs, names in os.walk(directory, followlinks=False):
        for name in dirs + names:
            path = Path(parent) / name
            info = path.lstat()
            if (path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400
                    or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))):
                raise RuntimeError("Runtime inputs must contain only regular files and directories.")
        for name in sorted(names):
            path = Path(parent) / name
            with path.open("rb") as stream:
                result[path.relative_to(directory).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def validate_inputs(inputs, supplied):
    if supplied.get("architecture") != "x86_64" or supplied.get("reviewed_redistribution") is not True:
        raise RuntimeError("Runtime architecture and redistribution review required.")
    sources = supplied.get("sources")
    if not isinstance(sources, dict) or set(sources) != set(PARTS):
        raise RuntimeError("Provide reviewed provenance for every runtime input.")
    for part, provenance in sources.items():
        if not isinstance(provenance, dict):
            raise RuntimeError(f"Invalid provenance: {part}")
        for field in ("origin", "version", "review_notes"):
            if not isinstance(provenance.get(field), str) or not provenance[field].strip():
                raise RuntimeError(f"Missing provenance field {field}: {part}")
        digest = provenance.get("source_sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            raise RuntimeError(f"Missing source SHA-256: {part}")
    file_map = supplied.get("files")
    if not isinstance(file_map, dict) or set(file_map) != set(PARTS):
        raise RuntimeError("Expected reviewed python, node, postgres, pango and notices inputs.")
    for part in PARTS:
        if not isinstance(file_map[part], dict) or not file_map[part]:
            raise RuntimeError(f"Missing file inventory: {part}")
        if inventory(inputs / part) != file_map[part]:
            raise RuntimeError(f"Input file inventory mismatch: {part}")


def main():
    if os.name != "nt" or len(sys.argv) != 2:
        raise SystemExit("Usage on Windows: python tools/desktop/build-installer.py <reviewed-runtime-directory>")
    inputs = Path(sys.argv[1]).resolve()
    if ROOT in inputs.parents or inputs == ROOT:
        raise RuntimeError("Runtime inputs must be outside the source repository.")
    if STAGE.exists():
        raise RuntimeError("Existing installer-stage found. Review and remove only that build output before rebuilding.")
    # Nuxt builds from the working tree, so reject untracked non-ignored
    # source as well as modified tracked files. Only the local generated
    # modules.json may differ from the release commit.
    changed = output(["git", "status", "--porcelain", "--untracked-files=normal"]).splitlines()
    if any(line != " M frontend/modules.json" for line in changed):
        raise RuntimeError("Use a clean committed build checkout, without untracked source files.")
    release = output(["git", "rev-parse", "HEAD"])
    supplied = json.loads((inputs / "runtime-inputs.json").read_text(encoding="utf-8"))
    validate_inputs(inputs, supplied)
    for required in ("python/python.exe", "node/node.exe", "postgres/bin/postgres.exe",
                     "postgres/bin/initdb.exe", "postgres/bin/pg_ctl.exe",
                     "postgres/bin/psql.exe", "postgres/bin/pg_dump.exe",
                     "postgres/bin/pg_restore.exe", "pango/bin/libpango-1.0-0.dll"):
        if not (inputs / required).is_file():
            raise RuntimeError(f"Required runtime file missing: {required}")
    runtime = STAGE / "runtime"
    runtime.mkdir(parents=True)
    for part in PARTS:
        shutil.copytree(inputs / part, runtime / part)
    # Re-check copy against the approved input inventory.
    for part in PARTS:
        if inventory(runtime / part) != supplied["files"][part]:
            raise RuntimeError(f"Runtime copy mismatch: {part}")
    python = runtime / "python" / "python.exe"
    run([python, "-I", "-c", "import sys,struct,ssl,ctypes; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8"])
    run([runtime / "node" / "node.exe", "-e", "if(process.arch!=='x64'||process.versions.node.split('.')[0]!=='22')process.exit(1)"])
    # Copy only committed application sources, templates and migration files.
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.zip"
        run(["git", "archive", "--format=zip", "-o", archive, release,
             "backend/app", "backend/alembic", "backend/alembic.ini",
             "backend/pyproject.toml", "backend/uv.lock", "backend/templates",
             "backend/scripts", "tools/desktop", "LICENSE", "README.md"])
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(runtime)
    backend = runtime / "backend"
    req = STAGE / "requirements.txt"
    run(["uv", "export", "--frozen", "--no-dev", "--no-emit-project",
         "--format", "requirements-txt", "--output-file", req], cwd=backend)
    # Full relocatable CPython (not embeddable _pth or copied venv) required.
    site = runtime / "python" / "Lib" / "site-packages"
    site.mkdir(parents=True, exist_ok=True)
    run(["uv", "pip", "sync", "--python", python, "--target", site,
         "--require-hashes", "--only-binary", ":all:", req], cwd=backend)
    # The app is imported from bundled source; filesystem discovery keeps
    # module packages and migrations available without editable installs.
    env = dict(os.environ, WEASYPRINT_DLL_DIRECTORIES=str(runtime / "pango" / "bin"))
    run([python, "-I", "-c",
         "import fastapi,asyncpg,alembic,weasyprint,uvicorn; assert weasyprint.HTML(string='<p>Dental Desk</p>').write_pdf().startswith(b'%PDF')"],
        cwd=backend, env=env)
    run([runtime / "postgres" / "bin" / "postgres.exe", "--version"])
    # Build the original full-layer SSR application using the pnpm lockfile.
    build_env = dict(os.environ, DENTAL_DESK_DESKTOP="1",
                     API_BASE_URL_SERVER="http://127.0.0.1:8000",
                     API_BASE_URL="http://127.0.0.1:3000",
                     NUXT_API_PROXY="true", NUXT_DEVTOOLS="false",
                     NODE_OPTIONS="--max-old-space-size=8192")
    # Use the reviewed Node 22 executable for the full build, even when
    # a developer has a different major on PATH. pnpm is a build-only tool.
    for key in list(build_env):
        if key.upper() in {"PATH", "NODE_PATH", "NODE_OPTIONS"}:
            build_env.pop(key)
    build_env["PATH"] = str(runtime / "node") + os.pathsep + os.environ.get("PATH", "")
    build_env["NODE_OPTIONS"] = "--max-old-space-size=8192"
    run(["cmd.exe", "/d", "/c", "pnpm install --frozen-lockfile"], cwd=FRONTEND, env=build_env)
    run([runtime / "node" / "node.exe", "scripts/modules-json.mjs", "./module_layers"], cwd=FRONTEND, env=build_env)
    run(["cmd.exe", "/d", "/c", "pnpm run build"], cwd=FRONTEND, env=build_env)
    shutil.copytree(FRONTEND / ".output", runtime / "frontend" / ".output")
    (runtime / "runtime-manifest.json").write_text(json.dumps({
        "release": release, "architecture": "x86_64", "runtime_inputs": supplied.get("sources", {}),
    }, indent=2), encoding="utf-8")
    # Prevent accidentally distributing .env files from generated build output.
    for path in runtime.rglob("*"):
        if path.is_file() and (path.name == ".env" or path.name.startswith(".env.")):
            raise RuntimeError("A dotenv file was found in the staging payload.")
    bundle_dir = TAURI / "target" / "x86_64-pc-windows-msvc" / "release" / "bundle" / "nsis"
    # Do not mistake an installer from an earlier run for the current build.
    before = {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in bundle_dir.glob("*.exe")}
    run(["cargo", "tauri", "build", "--target", "x86_64-pc-windows-msvc",
         "--features", "installed-runtime", "--config", "src-tauri/tauri.installer.conf.json",
         "--bundles", "nsis"], cwd=FRONTEND, env=build_env)
    candidates = [p for p in bundle_dir.glob("*.exe") if p.stat().st_size > 0
                  and before.get(p) != (p.stat().st_mtime_ns, p.stat().st_size)]
    if len(candidates) != 1:
        raise RuntimeError("Expected exactly one new or updated NSIS installer. Review the actual build output.")
    artifact = candidates[0]
    with artifact.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {
        "release": release,
        "installer": str(artifact.relative_to(ROOT)),
        "bytes": artifact.stat().st_size,
        "sha256": digest,
        "status": "candidate; signature and clean-machine acceptance pending",
    }
    (STAGE / "build-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("Candidate installer created. Signing and clean-machine acceptance remain required.")


if __name__ == "__main__":
    main()
