"""Read Windows display device names for diagnostics, independently of inference."""

import ctypes
import platform
from ctypes import wintypes


class DisplayDevice(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("name", wintypes.WCHAR * 32),
                ("description", wintypes.WCHAR * 128), ("flags", wintypes.DWORD),
                ("device_id", wintypes.WCHAR * 128), ("device_key", wintypes.WCHAR * 128)]


def host_inventory() -> dict:
    info = dict(type="host", os=platform.system(), os_release=platform.release(),
                architecture=platform.machine(), display_devices=[])
    if info["os"] == "Windows":
        try:
            enum = ctypes.WinDLL("user32").EnumDisplayDevicesW
            index = 0
            device = DisplayDevice()
            device.size = ctypes.sizeof(device)
            while enum(None, index, ctypes.byref(device), 0):
                if device.description and device.description not in info["display_devices"]:
                    info["display_devices"].append(device.description)
                index += 1
        except OSError as exc:
            info["display_inventory_error"] = str(exc)
    return info
