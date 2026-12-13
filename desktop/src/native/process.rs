//! Windows process ownership and single-instance activation.
use std::{
    ffi::OsString, os::windows::process::CommandExt, path::Path, process::Command, thread,
    time::Duration,
};
use windows::{
    core::{w, Result, PCWSTR},
    Win32::{
        Foundation::{CloseHandle, GetLastError, ERROR_ALREADY_EXISTS, HANDLE},
        System::{
            JobObjects::*,
            Threading::{CreateMutexW, GetCurrentProcess, CREATE_NO_WINDOW},
        },
        UI::WindowsAndMessaging::{
            FindWindowW, IsIconic, SetForegroundWindow, ShowWindow, SW_RESTORE,
        },
    },
};

struct Owned(HANDLE);

impl Drop for Owned {
    fn drop(&mut self) {
        // SAFETY: this is the only owner of a successful Create* handle.
        unsafe {
            let _ = CloseHandle(self.0);
        }
    }
}

/// The job also owns every WebView2 process launched for this user profile.
/// Keep the non-inheritable handle until Windows tears down the host itself.
/// This covers both orderly exit and termination in Task Manager.
pub fn own_process_tree() -> Result<()> {
    unsafe {
        let job = Owned(CreateJobObjectW(None, None)?);
        let mut limits = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject(
            job.0,
            JobObjectExtendedLimitInformation,
            std::ptr::from_ref(&limits).cast(),
            size_of_val(&limits) as u32,
        )?;
        AssignProcessToJobObject(job.0, GetCurrentProcess())?;
        // Closing the job here would kill the caller as well.
        std::mem::forget(job);
        Ok(())
    }
}

pub struct Instance {
    _instance: Owned,
    _installer_guard: Owned,
}

impl Instance {
    pub fn claim() -> Result<Option<Self>> {
        unsafe {
            let instance = Owned(CreateMutexW(
                None,
                false,
                w!("Local\\ViceCitySaves-Window"),
            )?);
            if GetLastError() == ERROR_ALREADY_EXISTS {
                for _ in 0..50 {
                    if let Ok(hwnd) = FindWindowW(PCWSTR::null(), super::TITLE) {
                        if IsIconic(hwnd).as_bool() {
                            let _ = ShowWindow(hwnd, SW_RESTORE);
                        }
                        let _ = SetForegroundWindow(hwnd);
                        break;
                    }
                    thread::sleep(Duration::from_millis(100));
                }
                return Ok(None);
            }
            let installer = Owned(CreateMutexW(
                None,
                false,
                w!("Local\\ViceCitySaves-Desktop"),
            )?);
            Ok(Some(Self {
                _instance: instance,
                _installer_guard: installer,
            }))
        }
    }
}

/// Keep the documented service flags and the original worker ABI. No shell
/// interpolation, no extra browser and no change to the caller's cwd or pipes.
pub fn forward(base: &Path, args: &[OsString]) -> std::io::Result<i32> {
    let status = Command::new(base.join("ViceCityEngine.exe"))
        .args(args)
        .creation_flags(CREATE_NO_WINDOW.0)
        .status()?;
    Ok(status.code().unwrap_or(1))
}
