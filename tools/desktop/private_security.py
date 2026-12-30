"""Windows current-user DPAPI and private-profile ACL helpers."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import stat
import subprocess
import uuid


class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def dpapi(data: bytes, *, decrypt: bool = False) -> bytes:
    if os.name != "nt":
        raise RuntimeError("DPAPI requires Windows.")
    if not data or len(data) > 1024 * 1024:
        raise RuntimeError("Invalid private credentials size.")
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    args = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.POINTER(Blob),
            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    crypt.CryptProtectData.argtypes = args
    crypt.CryptProtectData.restype = wintypes.BOOL
    crypt.CryptUnprotectData.argtypes = args
    crypt.CryptUnprotectData.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)))
    output = Blob()
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    try:
        # UI forbidden; intentionally not CRYPTPROTECT_LOCAL_MACHINE.
        if not operation(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(output)):
            raise RuntimeError("Windows could not unlock/protect the private credentials. Use the original Windows account.")
        return ctypes.string_at(output.pbData, output.cbData)
    finally:
        ctypes.memset(buffer, 0, len(data))
        if output.pbData:
            ctypes.memset(output.pbData, 0, output.cbData)
            kernel.LocalFree(output.pbData)


def reject_link(path: Path):
    info = path.lstat()
    if path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
        raise RuntimeError("Private data contains a link or reparse point; refusing operation.")
    return info


def check_tree(root: Path):
    reject_link(root)
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            info = reject_link(Path(parent) / name)
            if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
                raise RuntimeError("Private data contains a non-regular file.")


def protect_profile(profile: Path, env: dict[str, str], *, existing_plaintext=False):
    reject_link(profile)
    if not profile.is_dir():
        raise RuntimeError("Private profile is not a directory.")
    if existing_plaintext:
        check_tree(profile)
    ps = Path(__file__).with_name("protect-private-profile.ps1")
    args = ["powershell.exe", "-NoProfile", "-NonInteractive",
            "-ExecutionPolicy", "Bypass", "-File", str(ps), str(profile)]
    if existing_plaintext:
        args.append("-ResetChildren")
    subprocess.run(args, env=env, check=True, timeout=600)


def write_credentials(profile: Path, config: dict):
    target = profile / "profile.dpapi"
    if target.exists():
        raise RuntimeError("Protected credentials already exist.")
    raw = json.dumps(config, separators=(",", ":")).encode("utf-8")
    encrypted = dpapi(raw)
    temp = profile / ("profile-" + uuid.uuid4().hex + ".tmp")
    try:
        with temp.open("xb") as handle:
            handle.write(encrypted)
            handle.flush()
            os.fsync(handle.fileno())
        if dpapi(temp.read_bytes(), decrypt=True) != raw:
            raise RuntimeError("Protected credentials could not be verified.")
        # Windows rename refuses replacing an existing target.
        temp.rename(target)
    finally:
        temp.unlink(missing_ok=True)


def load_credentials(profile: Path, validate):
    protected = profile / "profile.dpapi"
    legacy = profile / "profile.json"
    if protected.exists():
        reject_link(protected)
        config = json.loads(dpapi(protected.read_bytes(), decrypt=True))
        validate(config)
        if legacy.exists():
            reject_link(legacy)
            if json.loads(legacy.read_text(encoding="utf-8")) != config:
                raise RuntimeError("Legacy and protected credentials disagree; no file was removed.")
            legacy.unlink()
        return config
    if not legacy.is_file():
        raise RuntimeError("Private credentials are missing; do not reset the database.")
    reject_link(legacy)
    config = json.loads(legacy.read_text(encoding="utf-8"))
    validate(config)
    write_credentials(profile, config)
    # Only remove the old file after DPAPI round-trip verification.
    legacy.unlink()
    return config
