"""Small Windows desktop helpers; never change the save/transfer worker protocol."""
import contextlib
import errno
import os
import traceback
from pathlib import Path

MUTEX_NAME = 'Local\\ViceCitySaves-Desktop'


def log_path():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'ViceCitySaves' / 'logs' / 'startup.log'


def open_log():
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 1024 * 1024:
        path.replace(path.with_suffix('.previous.log'))
    return path.open('a', encoding='utf-8', buffering=1)


def error_message(error):
    if getattr(error, 'errno', None) == errno.EADDRINUSE or getattr(error, 'winerror', None) == 10048:
        return ('The local editor port is already in use. Close the other copy of ViceCitySaves '
                'or Save Garage, then open ViceCitySaves again.\n\n'
                'If another application uses that port, start ViceCitySaves.exe --port 7284.')
    return ('ViceCitySaves could not start. Try reinstalling the latest Windows setup. '
            'Your saved files and backups are kept separately from the installation.\n\n'
            'Startup details: ' + str(log_path()))


def show_error(error):
    try:
        with open_log() as log:
            traceback.print_exception(type(error), error, error.__traceback__, file=log)
    except OSError:
        pass
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, error_message(error), 'ViceCitySaves', 0x10)


@contextlib.contextmanager
def install_guard():
    """Let Inno Setup detect the running app before replacing its files."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        kernel.CloseHandle(handle)
