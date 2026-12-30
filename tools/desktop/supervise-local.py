"""Windows development supervisor; no native permissions are exposed to the webview.

Use a separate kill-on-close Windows Job Object for each owned service.
Workers wait for a pipe handshake before spawning descendants, so a failed
job assignment cannot leave unmanaged processes. Only the backend receives
a graceful shutdown request; development tools are stopped by their jobs.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
SCRIPT = Path(__file__).resolve()
TOOLS = SCRIPT.parent
BACKEND_PYTHON = BACKEND / '.venv' / 'Scripts' / 'python.exe'
BASE_PYTHON = Path(sys.base_prefix) / 'python.exe'
# Bundled Python is a real relocatable interpreter, not a development venv.
INSTALLED = (ROOT / 'runtime-manifest.json').is_file()
if INSTALLED:
    BACKEND_PYTHON = ROOT / 'python' / 'python.exe'
    BASE_PYTHON = BACKEND_PYTHON


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def json_ready(url: str) -> bool:
    """Direct, non-redirecting, bounded JSON readiness probe."""
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(url, timeout=3) as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                return False
            # Readiness responses are tiny. Don't accept HTML or malformed JSON.
            data = json.loads(response.read(65537))
            return isinstance(data, dict)
    except (OSError, URLError, HTTPError, ValueError):
        return False


def port_free(port: int) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            raise RuntimeError(f"Port {port} is occupied. Stop the previous service manually.") from None


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
    )]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BasicLimits),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class WindowsJob:
    def __init__(self):
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.api.CreateJobObjectW.restype = wintypes.HANDLE
        self.api.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
        ]
        self.api.SetInformationJobObject.restype = wintypes.BOOL
        self.api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.api.OpenProcess.restype = wintypes.HANDLE
        self.api.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.api.AssignProcessToJobObject.restype = wintypes.BOOL
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        self.api.CloseHandle.restype = wintypes.BOOL
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = _ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
        # JobObjectExtendedLimitInformation = 9.
        if not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            raise error

    def assign(self, pid: int) -> None:
        # PROCESS_SET_QUOTA | PROCESS_TERMINATE
        process = self.api.OpenProcess(0x0100 | 0x0001, False, pid)
        if not process:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if not self.api.AssignProcessToJobObject(self.handle, process):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            self.api.CloseHandle(process)

    def close(self) -> None:
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


class OwnedService:
    def __init__(self, role: str, env: dict[str, str] | None = None):
        self.role = role
        self.job = WindowsJob()
        self.process = None
        try:
            self.process = subprocess.Popen(
                # Windows venv python.exe may be a redirector that creates a
                # child immediately. Use the base interpreter for the gated
                # bootstrap, then launch the venv from inside the job.
                [str(BASE_PYTHON), "-I", "-u", str(SCRIPT), "--worker", role],
                cwd=BACKEND,
                env=env,
                stdin=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
            )
            self.job.assign(self.process.pid)
            # No worker creates descendants before this handshake.
            self.process.stdin.write(b"start\n")
            self.process.stdin.flush()
        except BaseException:
            try:
                if self.process is not None:
                    if self.process.poll() is None:
                        self.process.kill()
                    self.process.wait()
                    self.process.stdin.close()
            finally:
                self.job.close()
            raise

    def check(self) -> None:
        code = self.process.poll()
        if code is not None:
            raise RuntimeError(f"{self.role} exited unexpectedly (code {code}). See its console output.")

    def stop(self) -> None:
        try:
            self.process.stdin.close()
            if self.role == "backend" and self.process.poll() is None:
                print("Stopping FastAPI gracefully...", flush=True)
                try:
                    self.process.wait(timeout=35)
                except subprocess.TimeoutExpired:
                    print("Backend shutdown timed out; closing its owned process job.", flush=True)
        finally:
            self.job.close()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"Warning: {self.role} process exit was not confirmed.", flush=True)


def wait_ready(url: str, label: str, seconds: int, services: list[OwnedService]) -> None:
    print(f"Checking {label}...", flush=True)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for service in services:
            service.check()
        if json_ready(url):
            for service in services:
                service.check()
            print(f"{label} ready.", flush=True)
            return
        time.sleep(1)
    raise RuntimeError(f"{label} readiness timed out. Check the service output above.")


def run_backend() -> int:
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    from app.config import settings
    from sqlalchemy.engine import make_url
    import uvicorn

    db = make_url(settings.DATABASE_URL)
    if (
        db.drivername != "postgresql+asyncpg"
        or db.host not in {"127.0.0.1", "localhost", "::1"}
        or any(key.lower() in {"host", "port", "service", "dsn"} for key in db.query)
    ):
        raise RuntimeError("Managed development mode requires a local PostgreSQL connection.")
    if settings.ENVIRONMENT != "development" or settings.STORAGE_BACKEND != "local":
        raise RuntimeError("Managed development mode requires development environment and local storage.")

    os.environ["FORWARDED_ALLOW_IPS"] = "127.0.0.1,::1"
    server = uvicorn.Server(uvicorn.Config(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        forwarded_allow_ips="127.0.0.1,::1",
        timeout_graceful_shutdown=25,
    ))

    def watch_parent():
        # EOF when the supervisor shuts down or closes its control pipe.
        sys.stdin.buffer.read(1)
        server.should_exit = True

    threading.Thread(target=watch_parent, daemon=True).start()
    server.run()
    return 0 if server.started else 1


def worker(role: str) -> int:
    if sys.stdin.buffer.readline() != b"start\n":
        return 2
    if role == "backend":
        # The real venv interpreter (including any redirector child) is
        # now a descendant of the assigned bootstrap. Inherit the pipe
        # so the backend can observe EOF on supervisor shutdown.
        return subprocess.call(
            [str(BACKEND_PYTHON), "-u", str(SCRIPT), "--backend"],
            cwd=BACKEND,
        )
    if INSTALLED:
        if role == "frontend":
            env = dict(os.environ)
            env.update({
                "NODE_ENV": "production", "HOST": "127.0.0.1", "PORT": "3000",
                "NUXT_API_BASE_URL_SERVER": "http://127.0.0.1:8000",
                "NUXT_PUBLIC_API_BASE_URL": "http://127.0.0.1:3000",
                "NUXT_API_PROXY": "true",
            })
            return subprocess.call(
                [str(ROOT / "node" / "node.exe"), str(FRONTEND / ".output" / "server" / "index.mjs")],
                cwd=FRONTEND, env=env, stdin=subprocess.DEVNULL,
            )
        if role == "desktop":
            # Only the supervising launcher may request shell mode.
            exe = os.environ["DENTAL_DESK_INSTALLED_EXE"]
            return subprocess.call([exe, "--managed-shell"], stdin=subprocess.DEVNULL)
        raise RuntimeError("Unknown installed worker role.")
    scripts = {"frontend": "start-frontend.ps1", "desktop": "start-desktop.ps1"}
    if role not in scripts:
        raise RuntimeError("Unknown worker role.")
    return subprocess.call(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(TOOLS / scripts[role])],
        cwd=FRONTEND,
        stdin=subprocess.DEVNULL,
    )


def preflight(*, private: bool = False) -> None:
    if os.name != "nt":
        raise RuntimeError("This development supervisor is Windows-only.")
    if not BASE_PYTHON.is_file() or not BACKEND_PYTHON.is_file():
        raise RuntimeError("The base Python interpreter or backend venv is missing.")
    for name in (("powershell.exe",) if INSTALLED else ("node", "pnpm", "cargo", "powershell.exe")):
        if not shutil.which(name):
            raise RuntimeError(f"{name} is not available on PATH.")
    if INSTALLED:
        for path in (ROOT / "node" / "node.exe", FRONTEND / ".output" / "server" / "index.mjs"):
            if not path.is_file():
                raise RuntimeError("Installed runtime is incomplete.")
    if not private and not (BACKEND / ".env").is_file():
        raise RuntimeError("Missing backend/.env. Complete Phase 02 configuration first.")
    if not INSTALLED and not (FRONTEND / "node_modules" / ".bin" / "nuxt.cmd").is_file():
        raise RuntimeError("Run pnpm install --frozen-lockfile from frontend first.")
    if not INSTALLED and not (FRONTEND / "module_layers" / "agenda" / "frontend").is_dir():
        raise RuntimeError("Repair the module_layers symbolic link first.")
    if not os.environ.get("WEASYPRINT_DLL_DIRECTORIES"):
        os.environ["WEASYPRINT_DLL_DIRECTORIES"] = r"C:\msys64\ucrt64\bin"
    # Never adopt or terminate a previously running service.
    port_free(8000)
    port_free(3000)


def supervise(backend_env: dict[str, str] | None = None) -> int:
    services = []
    try:
        preflight(private=backend_env is not None)
        print("Starting local FastAPI (PostgreSQL must already be running).", flush=True)
        backend = OwnedService("backend", env=backend_env)
        services.append(backend)
        wait_ready("http://127.0.0.1:8000/health/ready", "FastAPI", 120, services)
        wait_ready("http://127.0.0.1:8000/api/v1/auth/setup/status", "Backend setup API", 60, services)

        print("Starting original Nuxt SSR frontend.", flush=True)
        frontend = OwnedService("frontend")
        services.append(frontend)
        wait_ready("http://127.0.0.1:3000/api/v1/auth/setup/status", "Nuxt API proxy", 240, services)

        print("Launching Tauri. First Rust compilation may take time.", flush=True)
        desktop_env = dict(os.environ)
        desktop_env["DENTAL_DESK_WEBVIEW_PROFILE"] = "private" if backend_env is not None else "existing"
        desktop = OwnedService("desktop", env=desktop_env)
        services.append(desktop)
        while desktop.process.poll() is None:
            backend.check()
            frontend.check()
            time.sleep(1)
        return desktop.process.returncode
    except KeyboardInterrupt:
        print("Desktop launch interrupted.", flush=True)
        return 130
    except Exception as exc:
        print(f"Dental Desk startup/runtime error: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        for service in reversed(services):
            try:
                service.stop()
            except Exception as exc:
                print(f"Cleanup warning ({service.role}): {exc}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        raise SystemExit(worker(sys.argv[2]))
    if sys.argv[1:] == ["--backend"]:
        raise SystemExit(run_backend())
    if INSTALLED and len(sys.argv) == 4 and sys.argv[1] == "--installed":
        from installed_entry import main as installed_main
        raise SystemExit(installed_main(sys.argv[2], sys.argv[3], supervise, preflight))
    if len(sys.argv) == 3 and sys.argv[1] == "--private":
        from private_postgres import execute
        raise SystemExit(execute(sys.argv[2], supervise, preflight))
    if sys.argv[1:]:
        raise SystemExit("Unexpected supervisor arguments.")
    raise SystemExit(supervise())
