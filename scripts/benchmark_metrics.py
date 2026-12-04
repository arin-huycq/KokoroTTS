"""Windows process counters for the benchmark worker and its FFmpeg children."""

import ctypes as c
import os
import subprocess
import threading
from shutil import which
from time import perf_counter


class Memory(c.Structure):
    _fields_ = [("cb", c.c_uint32), ("faults", c.c_uint32)] + [
        (name, c.c_size_t) for name in ("peak_ws", "ws", "peak_paged", "paged",
                                        "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")
    ]


class ProcessMeter:
    def __init__(self, pid):
        self.kernel = c.WinDLL("kernel32", use_last_error=True)
        self.psapi = c.WinDLL("psapi", use_last_error=True)
        self.kernel.OpenProcess.restype = c.c_void_p
        self.handle = c.c_void_p(self.kernel.OpenProcess(0x410, False, pid))
        if not self.handle:
            raise c.WinError(c.get_last_error())
        self.peak_mib = self.peak_cpu = self.cpu = 0.0
        self.last = None
        self.sample()

    def sample(self):
        times = [c.c_uint64() for _ in range(4)]
        if not self.kernel.GetProcessTimes(self.handle, *(c.byref(t) for t in times)):
            raise c.WinError(c.get_last_error())
        cpu = (times[2].value + times[3].value) / 1e7
        now = perf_counter()
        if self.last is not None and now - self.last >= 0.2:
            self.peak_cpu = max(self.peak_cpu, 100 * (cpu - self.last_cpu)
                                / ((now - self.last) * (os.cpu_count() or 1)))
        if self.last is None or now - self.last >= 0.2:
            self.last, self.last_cpu = now, cpu
        self.cpu = cpu
        mem = Memory()
        mem.cb = c.sizeof(mem)
        if self.psapi.GetProcessMemoryInfo(self.handle, c.byref(mem), mem.cb):
            self.peak_mib = max(self.peak_mib, mem.peak_ws / 2**20)

    def close(self):
        self.kernel.CloseHandle(self.handle)


class GpuMonitor:
    """Optional device-wide NVIDIA counters. Never infer node placement from these."""

    def __init__(self):
        self.process = None
        self.rows = {}
        exe = which("nvidia-smi")
        if exe:
            self.process = subprocess.Popen(
                [exe, "--query-gpu=index,utilization.gpu,memory.used", "--format=csv,noheader,nounits", "-l", "1"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.thread = threading.Thread(target=self.read, daemon=True)
            self.thread.start()

    def read(self):
        for line in self.process.stdout:
            try:
                device, util, mib = map(int, line.split(","))
            except ValueError:
                continue
            values = self.rows.setdefault(device, [0, 0, 0])
            values[0] += 1
            values[1] = max(values[1], util)
            values[2] = max(values[2], mib)

    def close(self):
        if self.process:
            self.process.terminate()
            self.process.wait(timeout=10)
            self.thread.join()
            self.process.stdout.close()
        return {k: dict(samples=n, peak_util_percent=u, peak_vram_mib=m)
                for k, (n, u, m) in self.rows.items()}
