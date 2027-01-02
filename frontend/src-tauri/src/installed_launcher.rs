//! Installed outer process supervises a bundled Python launcher.
//! The same executable is opened once more by the owned desktop worker.
use std::{
    os::windows::process::CommandExt,
    path::PathBuf,
    process::{Command, Stdio},
};

const CREATE_NO_WINDOW: u32 = 0x08000000;

#[link(name = "user32")]
extern "system" {
    fn MessageBoxW(
        hwnd: *mut std::ffi::c_void,
        text: *const u16,
        caption: *const u16,
        flags: u32,
    ) -> i32;
}

fn message(text: &str) {
    let text: Vec<u16> = text.encode_utf16().chain([0]).collect();
    let title: Vec<u16> = "Dental Desk".encode_utf16().chain([0]).collect();
    // Both strings are NUL terminated and live for the duration of the call.
    unsafe {
        MessageBoxW(std::ptr::null_mut(), text.as_ptr(), title.as_ptr(), 0x10);
    }
}

pub fn is_managed_shell() -> bool {
    std::env::args().nth(1).as_deref() == Some("--managed-shell")
        && std::env::var("DENTAL_DESK_INSTALLED_EXE").is_ok()
}

pub fn launch() -> i32 {
    match run() {
        Ok(0) => 0,
        Ok(code) => {
            message("Dental Desk could not complete startup or maintenance. Close other Dental Desk instances and check the installed runtime. For upgrades, run the application with --upgrade after reviewing the release and backup instructions. No database reset was requested.");
            code
        }
        Err(_) => {
            message("The installed Dental Desk runtime is missing or could not be started.");
            1
        }
    }
}

fn run() -> std::io::Result<i32> {
    let exe = std::env::current_exe()?;
    let root: PathBuf = exe
        .parent()
        .ok_or_else(|| std::io::Error::other("Missing install path"))?
        .join("runtime");
    let action = match std::env::args().nth(1).as_deref() {
        None => "run",
        Some("--upgrade") => "upgrade",
        Some("--backup") => "backup",
        Some("--verify") => "verify",
        Some("--restore-check") => "restore-check",
        Some("--auto-backup-on") => "auto-backup-on",
        Some("--auto-backup-off") => "auto-backup-off",
        _ => return Ok(2),
    };
    if !root.join("runtime-manifest.json").is_file() {
        return Ok(1);
    }
    let status = Command::new(root.join("python").join("python.exe"))
        .args(["-E", "-B", "-u"])
        .arg(
            root.join("tools")
                .join("desktop")
                .join("supervise-local.py"),
        )
        .arg("--installed")
        .arg(&exe)
        .arg(action)
        .current_dir(&root)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(CREATE_NO_WINDOW)
        .status()?;
    Ok(status.code().unwrap_or(1))
}
