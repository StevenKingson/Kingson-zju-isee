"""Placement and single-instance restore for the tea room editor."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt
import sys
import time
import tkinter as tk

TITLE = "茶会 · 网站管理器"


def centered(area, size, anchor=None):
    """Position in desktop coordinates, including screens left of/above the primary."""
    left, top, right, bottom = area
    width, height = min(size[0], right - left), min(size[1], bottom - top)
    x1, y1, x2, y2 = anchor or area
    x = min(max(left, (x1 + x2 - width) // 2), right - width)
    y = min(max(top, (y1 + y2 - height) // 2), bottom - height)
    return x, y, width, height


def rect(r):
    return r.left, r.top, r.right, r.bottom


if sys.platform == "win32":
    user = ct.WinDLL("user32", use_last_error=True)
    user.MonitorFromWindow.restype = wt.HMONITOR
    user.FindWindowExW.restype = wt.HWND
    user.GetWindow.restype = wt.HWND
    monitor_callback = ct.WINFUNCTYPE(wt.BOOL, wt.HMONITOR, wt.HDC, wt.LPRECT, wt.LPARAM)
    window_callback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    class MonitorInfo(ct.Structure):
        _fields_ = [("size", wt.DWORD), ("screen", wt.RECT), ("work", wt.RECT), ("flags", wt.DWORD)]

    class Placement(ct.Structure):
        _fields_ = [("length", wt.UINT), ("flags", wt.UINT), ("show", wt.UINT),
                    ("min", wt.POINT), ("max", wt.POINT), ("normal", wt.RECT)]


def monitor_info(handle):
    info = MonitorInfo()
    info.size = ct.sizeof(info)
    if not user.GetMonitorInfoW(wt.HMONITOR(handle), ct.byref(info)):
        raise ct.WinError(ct.get_last_error())
    return info


def nearest(hwnd):
    return monitor_info(user.MonitorFromWindow(hwnd, 2))  # MONITOR_DEFAULTTONEAREST


def work_area(parent):
    if sys.platform == "win32" and parent.winfo_ismapped():
        try:
            return rect(nearest(wt.HWND(parent.winfo_id())).work)
        except OSError:
            pass
    return 0, 0, parent.winfo_screenwidth(), parent.winfo_screenheight()


def place_dialog(dialog, parent, width, height):
    dialog.transient(parent)
    x, y = parent.winfo_rootx(), parent.winfo_rooty()
    anchor = x, y, x + parent.winfo_width(), y + parent.winfo_height()
    left, top, width, height = centered(work_area(parent), (width, height + 42), anchor)
    # Tk's bare "-x" is an offset from the right edge. "+-x" is absolute.
    dialog.geometry(f"{width}x{max(1, height - 42)}+{left}+{top}")
    dialog.grab_set()


def check_visible(root):
    """Handle remapping and display changes without raising a background window."""
    if sys.platform != "win32" or root.state() not in ("normal", "zoomed") or not root.winfo_ismapped():
        return
    area = work_area(root)
    try:
        grab = root.grab_current()
    except (KeyError, tk.TclError):  # A native dialog or a ttk popdown can own the grab.
        return
    modal = grab.winfo_toplevel() if isinstance(grab, tk.Toplevel) else None
    if modal is not None and not modal.winfo_ismapped() and root.focus_displayof() is not None:
        # A transient may have stayed withdrawn when its parent came back.
        # Preserve the original editing widgets and never take another app's focus.
        modal.deiconify()
    for win in (root, modal):
        if win is None or win.state() != "normal" or not win.winfo_ismapped():
            continue
        x, y = win.winfo_rootx(), win.winfo_rooty()
        w, h = win.winfo_width(), win.winfo_height()
        left, top, right, bottom = area
        # Don't move a partially overlapping window while someone is dragging it.
        if x + w >= left + 80 and x < right - 80 and top + 22 <= y < bottom - 45:
            continue
        if win is root:
            min_width, min_height = win.minsize()
            w, h = max(w, min_width), max(h, min_height)
        x, y, w, h = centered(area, (w, h + 42))
        win.geometry(f"{w}x{max(1, h - 42)}+{x}+{y}")


def secondary_monitor():
    handles = []

    @monitor_callback
    def collect(handle, dc, bounds, data):
        handles.append(handle)
        return True

    if user.EnumDisplayMonitors(None, None, collect, 0):
        for handle in handles:
            info = monitor_info(handle)
            if not info.flags & 1:  # MONITORINFOF_PRIMARY
                return info
    raise RuntimeError("没有可用的副屏，保留原窗口位置。")


def manager_handle(pid):
    """Only the editor owning this project's lock; old lock files have no PID."""
    matches = []
    last = None
    while True:
        last = user.FindWindowExW(None, wt.HWND(last), "TkTopLevel", TITLE)
        if not last:
            break
        owner = wt.DWORD()
        thread = user.GetWindowThreadProcessId(wt.HWND(last), ct.byref(owner))
        if thread and (pid is None or owner.value == pid):
            matches.append((last, thread))
    if len(matches) != 1:
        raise RuntimeError("未能唯一识别已打开的管理器。请稍后再试。")
    return matches[0]


def owned_dialogs(main, thread):
    """Only actual owned dialogs, never Tk's helper, menu or tooltip windows."""
    dialogs = []

    @window_callback
    def collect(handle, data):
        hwnd = wt.HWND(handle)
        if handle == main or not user.IsWindowVisible(hwnd):
            return True
        name = ct.create_unicode_buffer(64)
        user.GetClassNameW(hwnd, name, len(name))
        if name.value in ("TkTopLevel", "#32770"):
            owner = user.GetWindow(hwnd, 4)  # GW_OWNER
            while owner:
                if owner == main:
                    dialogs.append(handle)
                    break
                owner = user.GetWindow(wt.HWND(owner), 4)
        return True

    user.EnumThreadWindows(thread, collect, 0)
    return dialogs


def restore_window(handle, monitor, *, main=False):
    """Restore within one work area without activating or switching applications."""
    hwnd = wt.HWND(handle)
    placement = Placement()
    placement.length = ct.sizeof(placement)
    if not user.GetWindowPlacement(hwnd, ct.byref(placement)):
        raise ct.WinError(ct.get_last_error())
    old = placement.normal
    size = old.right - old.left, old.bottom - old.top
    if main and (size[0] < 990 or size[1] < 660):
        size = 1100, 740
    elif min(size) <= 1:
        raise RuntimeError("无法读取窗口原来的大小。")
    x, y, width, height = centered(rect(monitor.work), size)
    # WINDOWPLACEMENT uses workspace coordinates, excluding the taskbar.
    x -= monitor.work.left - monitor.screen.left
    y -= monitor.work.top - monitor.screen.top
    placement.normal = wt.RECT(x, y, x + width, y + height)
    placement.flags = 0
    placement.show = 4  # SW_SHOWNOACTIVATE
    if not user.SetWindowPlacement(hwnd, ct.byref(placement)):
        raise ct.WinError(ct.get_last_error())


def raise_on_monitor(handle, monitor):
    """Respect Tk's actual minimum size after remapping, without stealing focus."""
    hwnd = wt.HWND(handle)
    bounds = wt.RECT()
    if not user.GetWindowRect(hwnd, ct.byref(bounds)):
        raise ct.WinError(ct.get_last_error())
    size = bounds.right - bounds.left, bounds.bottom - bounds.top
    x, y, w, h = centered(rect(monitor.work), size)
    # HWND_TOP, SWP_NOACTIVATE | SWP_NOOWNERZORDER. Keep the normal z-order band.
    if not user.SetWindowPos(hwnd, None, x, y, w, h, 0x10 | 0x200):
        raise ct.WinError(ct.get_last_error())


def window_status(handle):
    hwnd = wt.HWND(handle)
    bounds = wt.RECT()
    if not user.GetWindowRect(hwnd, ct.byref(bounds)):
        raise ct.WinError(ct.get_last_error())
    state = "已最小化" if user.IsIconic(hwnd) else "可见" if user.IsWindowVisible(hwnd) else "隐藏"
    return f"{state}，位置 {rect(bounds)}"


def restore_running(pid, *, secondary=False):
    """A second launch recovers the same process, including unsaved editor buffers."""
    if sys.platform != "win32":
        raise RuntimeError("网站管理器已经打开。请在原窗口继续编辑。")
    main, thread = manager_handle(pid)
    hwnd = wt.HWND(main)
    if user.IsHungAppWindow(hwnd):
        raise RuntimeError("管理器暂时没有响应。为保留编辑内容，未强制关闭。")
    monitor = secondary_monitor() if secondary else nearest(hwnd)
    if secondary:
        print(f"副屏工作区 {rect(monitor.work)}。原窗口{window_status(main)}。")
    if secondary or not user.IsZoomed(hwnd):
        restore_window(main, monitor, main=True)
    # Tk remaps a transient dialog asynchronously when its owner was minimized.
    time.sleep(0.2)
    dialogs = owned_dialogs(main, thread)
    if not user.IsZoomed(hwnd):
        raise_on_monitor(main, monitor)
    for dialog in reversed(dialogs):
        restore_window(dialog, monitor)
        raise_on_monitor(dialog, monitor)
    if secondary:
        for handle in [main, *dialogs]:
            print(window_status(handle))
            if (nearest(wt.HWND(handle)).flags & 1 or user.IsIconic(wt.HWND(handle))
                    or not user.IsWindowVisible(wt.HWND(handle))):
                raise RuntimeError("未能确认窗口已在副屏恢复，原编辑内容仍然保留。")
    else:
        user.SetForegroundWindow(wt.HWND(dialogs[0] if dialogs else main))
    return len(dialogs)
