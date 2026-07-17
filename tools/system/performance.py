from __future__ import annotations

import csv
import ctypes
import io
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path


def performance_summary() -> str:
    cpu_percent = _cpu_percent()
    memory = _memory_status()
    disk = _disk_status()
    battery = _battery_status()
    top_processes = _top_processes()

    lines = [
        "Here is what I can see from your PC right now:",
        f"- CPU: {cpu_percent:.1f}% load across {os.cpu_count() or 'unknown'} logical cores.",
        f"- RAM: {memory['used_gb']:.1f} GB used / {memory['total_gb']:.1f} GB total ({memory['load']}%).",
        f"- Disk ({disk['path']}): {disk['used_gb']:.1f} GB used / {disk['total_gb']:.1f} GB total ({disk['free_gb']:.1f} GB free).",
        f"- System: {platform.system()} {platform.release()} on {platform.machine()}.",
    ]

    if battery:
        lines.append(f"- Power: {battery}.")

    if top_processes:
        lines.append("- Top memory users:")
        lines.extend(f"  {index}. {name}: {memory_mb:.0f} MB" for index, (name, memory_mb) in enumerate(top_processes, start=1))

    if cpu_percent >= 85 or memory["load"] >= 85 or disk["free_gb"] < 10:
        lines.append("Performance looks pressured. I would check the top memory users, close heavy apps you do not need, and keep at least 10-15 GB free on the main drive.")
    else:
        lines.append("Overall, this looks okay from the basic counters.")

    return "\n".join(lines)


def is_performance_query(text: str) -> bool:
    text = text.lower()
    return any(
        phrase in text
        for phrase in [
            "pc performance",
            "computer performance",
            "system performance",
            "current performance",
            "cpu usage",
            "ram usage",
            "memory usage",
            "disk usage",
            "how is my pc",
            "about my pc",
        ]
    )


def _cpu_percent(sample_seconds: float = 0.35) -> float:
    first = _system_times()
    time.sleep(sample_seconds)
    second = _system_times()

    idle_delta = second["idle"] - first["idle"]
    total_delta = second["total"] - first["total"]
    if total_delta <= 0:
        return 0.0

    return max(0.0, min(100.0, 100.0 * (1.0 - idle_delta / total_delta)))


def _system_times() -> dict[str, int]:
    idle = _filetime()
    kernel = _filetime()
    user = _filetime()

    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return {"idle": 0, "total": 0}

    idle_value = _filetime_to_int(idle)
    kernel_value = _filetime_to_int(kernel)
    user_value = _filetime_to_int(user)
    return {"idle": idle_value, "total": kernel_value + user_value}


def _memory_status() -> dict[str, float]:
    status = _memory_status_ex()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return {"load": 0, "total_gb": 0.0, "used_gb": 0.0}

    total_gb = status.ullTotalPhys / (1024**3)
    available_gb = status.ullAvailPhys / (1024**3)
    return {
        "load": int(status.dwMemoryLoad),
        "total_gb": total_gb,
        "used_gb": total_gb - available_gb,
    }


def _disk_status() -> dict[str, float | str]:
    path = Path.home().anchor or "C:\\"
    total, used, free = shutil.disk_usage(path)
    return {
        "path": path,
        "total_gb": total / (1024**3),
        "used_gb": used / (1024**3),
        "free_gb": free / (1024**3),
    }


def _battery_status() -> str:
    status = _system_power_status()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return ""

    if status.BatteryFlag == 128:
        return "no battery detected"

    percent = "unknown" if status.BatteryLifePercent == 255 else f"{status.BatteryLifePercent}%"
    plugged = "plugged in" if status.ACLineStatus == 1 else "on battery"
    return f"{percent}, {plugged}"


def _top_processes(limit: int = 5) -> list[tuple[str, float]]:
    try:
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except Exception:
        return []

    if result.returncode != 0:
        return []

    processes = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) < 5:
            continue

        memory_text = row[4].replace(",", "").replace("K", "").strip()
        try:
            memory_mb = int(memory_text) / 1024
        except ValueError:
            continue
        processes.append((row[0], memory_mb))

    return sorted(processes, key=lambda item: item[1], reverse=True)[:limit]


def _filetime():
    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]

    return FILETIME()


def _filetime_to_int(filetime) -> int:
    return (filetime.dwHighDateTime << 32) + filetime.dwLowDateTime


def _memory_status_ex():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    return MEMORYSTATUSEX()


def _system_power_status():
    class SYSTEM_POWER_STATUS(ctypes.Structure):
        _fields_ = [
            ("ACLineStatus", ctypes.c_byte),
            ("BatteryFlag", ctypes.c_byte),
            ("BatteryLifePercent", ctypes.c_byte),
            ("SystemStatusFlag", ctypes.c_byte),
            ("BatteryLifeTime", ctypes.c_ulong),
            ("BatteryFullLifeTime", ctypes.c_ulong),
        ]

    return SYSTEM_POWER_STATUS()
