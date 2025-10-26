"""Minimal psutil compatibility layer for environments without binary wheels.

The performance benchmarks in this repository rely on ``psutil.Process`` to
report the current process' RSS usage.  When the real package is missing (for
example Python 3.13 without prebuilt Windows wheels) the tests only require a
handful of attributes, so we provide them here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterator, Optional, cast

__all__ = ["Process", "NoSuchProcess", "__version__"]
__version__ = "0.0-stub"


class NoSuchProcess(Exception):
    """Raised when the shim cannot access the requested pid."""


@dataclass
class _MemoryInfo:
    """Subset of ``psutil`` memory info used in the suite."""

    rss: int

    # Keep iterator semantics for tuple unpacking in tests.
    def __iter__(self) -> Iterator[int]:  # pragma: no cover
        yield self.rss


class Process:
    """Minimal ``psutil.Process`` stand-in exposing ``memory_info``."""

    def __init__(self, pid: Optional[int] = None) -> None:
        self.pid = pid if pid is not None else os.getpid()
        if self.pid != os.getpid():
            current_pid = os.getpid()
            message = (
                "shim only supports querying the current process "
                f"(pid {current_pid})"
            )
            raise NoSuchProcess(message)

    def memory_info(self) -> _MemoryInfo:
        return _MemoryInfo(rss=_get_process_rss(self.pid))

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"Process(pid={self.pid})"


# ---------------------------------------------------------------------------
# Platform helpers
# ---------------------------------------------------------------------------

if os.name == "nt":  # Windows path
    import ctypes
    from ctypes import wintypes

    _PROCESS_QUERY_INFORMATION = 0x0400
    _PROCESS_VM_READ = 0x0010

    class _ProcessMemoryCounters(ctypes.Structure):  # pragma: no cover
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _psapi = ctypes.WinDLL("psapi", use_last_error=True)

    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.OpenProcess.argtypes = [
        wintypes.DWORD,
        wintypes.BOOL,
        wintypes.DWORD,
    ]
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL

    _psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    _psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_ProcessMemoryCounters),
        wintypes.DWORD,
    ]

    def _get_process_rss(pid: int) -> int:
        handle = _kernel32.OpenProcess(
            _PROCESS_QUERY_INFORMATION | _PROCESS_VM_READ,
            wintypes.BOOL(False),
            wintypes.DWORD(pid),
        )
        if not handle:
            return 0
        try:
            counters = _ProcessMemoryCounters()
            counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
            ok = _psapi.GetProcessMemoryInfo(
                handle,
                ctypes.byref(counters),
                counters.cb,
            )
            if not ok:
                return 0
            return int(counters.WorkingSetSize)
        finally:
            _kernel32.CloseHandle(handle)

else:  # POSIX path

    def _procfs_rss(pid: int) -> Optional[int]:
        statm_path = f"/proc/{pid}/statm"
        try:
            with open(statm_path, "r", encoding="utf-8") as fh:
                fields = fh.readline().split()
            if len(fields) < 2:
                return None
            pages = int(fields[1])
            page_size = _get_page_size()
            return int(pages * page_size)
        except (OSError, ValueError):
            return None

    def _get_page_size() -> int:
        if hasattr(os, "sysconf"):
            page_size = cast(int, os.sysconf("SC_PAGE_SIZE"))
            return int(page_size)
        return 4096

    def _get_process_rss(pid: int) -> int:
        if pid != os.getpid():
            current_pid = os.getpid()
            message = (
                "shim only supports querying the current process "
                f"(pid {current_pid})"
            )
            raise NoSuchProcess(message)
        rss = _procfs_rss(pid)
        return rss or 0


# ---------------------------------------------------------------------------
# Optional helpers for API compatibility
# ---------------------------------------------------------------------------


def virtual_memory() -> _MemoryInfo:  # pragma: no cover - convenience fallback
    return _MemoryInfo(rss=_get_process_rss(os.getpid()))
