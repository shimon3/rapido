"""Windows notification-area icon, using only the standard library and Win32.

The hidden-window/message loop owns every shell/menu/icon resource.
A separate bounded action queue keeps slow application callbacks off that loop.
No network, new IPC endpoint, elevation, global hooks or external image decoder.
"""
from __future__ import annotations

import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import queue
import threading
import uuid

LOG = logging.getLogger(__name__)
OPEN, RESUME, PAUSE, CLIPBOARD, QUIT = range(1, 6)
COMMANDS = ((OPEN, "Ouvrir Rapido"), (RESUME, "Tout reprendre"),
            (PAUSE, "Tout mettre en pause"), (CLIPBOARD, "Surveiller le presse-papiers"),
            (QUIT, "Quitter Rapido"))
ICON_ID = 1
WM_DESTROY, WM_TIMER, WM_CONTEXTMENU = 2, 0x113, 0x7B
WM_TRAY = 0x8001
NIN_SELECT, NIN_KEYSELECT = 0x400, 0x401
NIM_ADD, NIM_MODIFY, NIM_DELETE, NIM_SETFOCUS, NIM_SETVERSION = range(5)
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO, NIF_SHOWTIP = 1, 2, 4, 16, 128


def _bounded_text(text, units):
    # Windows WCHAR buffers are bounded in UTF-16 units, not Python characters.
    return str(text).replace("\0", "").encode("utf-16-le")[:units * 2].decode("utf-16-le", "ignore")


def _signed_word(value):
    return C.c_int16(value & 0xffff).value


def decode_callback(wparam, lparam):
    """NOTIFYICON_VERSION_4: callback event, icon ID, signed screen position."""
    return lparam & 0xffff, (lparam >> 16) & 0xffff, _signed_word(wparam), _signed_word(wparam >> 16)


@dataclass(frozen=True)
class TrayActions:
    open: object
    resume: object
    pause: object
    toggle_clipboard: object
    clipboard_checked: object
    quit: object

    def invoke(self, command):
        callback = {OPEN: self.open, RESUME: self.resume, PAUSE: self.pause,
                    CLIPBOARD: self.toggle_clipboard}.get(command)
        if callback is not None:
            callback()


class NativeTray:
    def __init__(self, icon_path, actions, *, session_factory=None):
        self.icon_path = Path(icon_path)
        self.actions = actions
        self._session_factory = session_factory or _Win32Session
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._visible = threading.Event()
        self._quit = threading.Event()
        self._notifications = queue.Queue(maxsize=8)
        self._commands = queue.Queue(maxsize=32)
        self._thread = threading.Thread(target=self._run, name="rapido-win32-tray", daemon=True)
        self._worker = threading.Thread(target=self._work, name="rapido-tray-actions", daemon=True)

    @property
    def available(self):
        return self._visible.is_set() and not self._stop.is_set()

    def start(self, timeout=5):
        self._thread.start()
        if not self._ready.wait(timeout) or not self.available:
            self.stop()
            raise RuntimeError("Windows notification-area icon unavailable")
        self._worker.start()
        return self

    def notify(self, message, title="Rapido"):
        if not self.available:
            return False
        try:
            self._notifications.put_nowait((_bounded_text(message, 255), _bounded_text(title, 63)))
            return True
        except queue.Full:
            return False

    def stop(self):
        self._stop.set()
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(3)
        # Never wait for GUI/application callbacks that may themselves be quitting.
        return not self._thread.is_alive()

    def dispatch(self, command):
        if self._stop.is_set() or self._quit.is_set():
            return
        if command == QUIT:
            # Quit remains available even if the bounded action queue is full.
            self._quit.set()
            return
        if command not in (OPEN, RESUME, PAUSE, CLIPBOARD):
            return
        try:
            self._commands.put_nowait(command)
        except queue.Full:
            LOG.warning("Rapido tray action queue full")

    def _work(self):
        while not self._stop.is_set():
            if self._quit.is_set():
                self.stop()
                try:
                    self.actions.quit()
                except Exception:
                    LOG.exception("Rapido tray quit callback failed")
                return
            try:
                command = self._commands.get(timeout=.1)
            except queue.Empty:
                continue
            if not self._stop.is_set() and not self._quit.is_set():
                try:
                    self.actions.invoke(command)
                except Exception:
                    LOG.exception("Rapido tray action failed")

    def _run(self):
        try:
            self._session_factory(self).run()
        except Exception:
            LOG.exception("Rapido native tray unavailable")
        finally:
            self._visible.clear()
            self._stop.set()
            self._ready.set()


class _Win32Session:
    """Owner-thread-only native session. shell_notify injection is for tests only."""

    def __init__(self, owner, shell_notify=None):
        if os.name != "nt":
            raise RuntimeError("Win32 tray requires Windows")
        self.owner = owner
        self.user, self.kernel = C.WinDLL("user32", use_last_error=True), C.WinDLL("kernel32", use_last_error=True)
        self.shell = C.WinDLL("shell32", use_last_error=True)
        self.hwnd = self.icon = None
        self.registered = self.added = self.in_menu = False
        self.name = "RapidoTray_" + uuid.uuid4().hex
        self.retry_ticks = 0

        LRESULT = C.c_ssize_t
        self.WNDPROC = C.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)

        class WNDCLASS(C.Structure):
            _fields_ = [("style", W.UINT), ("lpfnWndProc", self.WNDPROC),
                        ("cbClsExtra", C.c_int), ("cbWndExtra", C.c_int),
                        ("hInstance", W.HINSTANCE), ("hIcon", W.HICON),
                        ("hCursor", W.HANDLE), ("hbrBackground", W.HBRUSH),
                        ("lpszMenuName", W.LPCWSTR), ("lpszClassName", W.LPCWSTR)]

        class GUID(C.Structure):
            _fields_ = [("Data1", W.DWORD), ("Data2", W.WORD), ("Data3", W.WORD),
                        ("Data4", C.c_ubyte * 8)]

        class NID(C.Structure):
            _fields_ = [("cbSize", W.DWORD), ("hWnd", W.HWND), ("uID", W.UINT),
                        ("uFlags", W.UINT), ("uCallbackMessage", W.UINT), ("hIcon", W.HICON),
                        ("szTip", W.WCHAR * 128), ("dwState", W.DWORD), ("dwStateMask", W.DWORD),
                        ("szInfo", W.WCHAR * 256), ("uVersion", W.UINT), ("szInfoTitle", W.WCHAR * 64),
                        ("dwInfoFlags", W.DWORD), ("guidItem", GUID), ("hBalloonIcon", W.HICON)]

        self.WNDCLASS, self.NID = WNDCLASS, NID
        self._bind(self.kernel, "GetModuleHandleW", W.HMODULE, W.LPCWSTR)
        self._bind(self.user, "RegisterClassW", W.ATOM, C.POINTER(WNDCLASS))
        self._bind(self.user, "UnregisterClassW", W.BOOL, W.LPCWSTR, W.HINSTANCE)
        self._bind(self.user, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR,
                   W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID)
        self._bind(self.user, "DefWindowProcW", LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
        self._bind(self.user, "DestroyWindow", W.BOOL, W.HWND)
        self._bind(self.user, "LoadImageW", W.HANDLE, W.HINSTANCE, W.LPCWSTR, W.UINT, C.c_int, C.c_int, W.UINT)
        self._bind(self.user, "DestroyIcon", W.BOOL, W.HICON)
        self._bind(self.user, "RegisterWindowMessageW", W.UINT, W.LPCWSTR)
        self._bind(self.user, "SetTimer", C.c_size_t, W.HWND, C.c_size_t, W.UINT, W.LPVOID)
        self._bind(self.user, "KillTimer", W.BOOL, W.HWND, C.c_size_t)
        self._bind(self.user, "GetMessageW", C.c_int, C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)
        self._bind(self.user, "TranslateMessage", W.BOOL, C.POINTER(W.MSG))
        self._bind(self.user, "DispatchMessageW", LRESULT, C.POINTER(W.MSG))
        self._bind(self.user, "PostQuitMessage", None, C.c_int)
        self._bind(self.user, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
        self._bind(self.user, "CreatePopupMenu", W.HMENU)
        self._bind(self.user, "DestroyMenu", W.BOOL, W.HMENU)
        self._bind(self.user, "AppendMenuW", W.BOOL, W.HMENU, W.UINT, C.c_size_t, W.LPCWSTR)
        self._bind(self.user, "SetMenuDefaultItem", W.BOOL, W.HMENU, W.UINT, W.UINT)
        self._bind(self.user, "TrackPopupMenuEx", W.UINT, W.HMENU, W.UINT, C.c_int, C.c_int, W.HWND, W.LPVOID)
        self._bind(self.user, "SetForegroundWindow", W.BOOL, W.HWND)
        self._bind(self.user, "GetCursorPos", W.BOOL, C.POINTER(W.POINT))
        self._bind(self.user, "EndMenu", W.BOOL)
        self._bind(self.shell, "Shell_NotifyIconW", W.BOOL, W.DWORD, C.POINTER(NID))
        self.shell_notify = shell_notify or self.shell.Shell_NotifyIconW
        self.instance = self.kernel.GetModuleHandleW(None)
        self.taskbar_created = self.user.RegisterWindowMessageW("TaskbarCreated")
        if not self.instance or not self.taskbar_created:
            raise C.WinError(C.get_last_error())
        self.callback = self.WNDPROC(self._window_proc)  # keep alive until unregister

    @staticmethod
    def _bind(dll, name, result, *args):
        fn = getattr(dll, name)
        fn.restype, fn.argtypes = result, list(args)

    def _nid(self, flags=0):
        nid = self.NID()
        nid.cbSize, nid.hWnd, nid.uID, nid.uFlags = C.sizeof(nid), self.hwnd, ICON_ID, flags
        return nid

    def _send(self, action, nid):
        return bool(self.shell_notify(action, C.byref(nid)))

    def _add(self):
        nid = self._nid(NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP)
        nid.uCallbackMessage, nid.hIcon, nid.szTip = WM_TRAY, self.icon, "Rapido"
        if not self._send(NIM_ADD, nid):
            return False
        self.added = True
        version = self._nid()
        version.uVersion = 4
        if not self._send(NIM_SETVERSION, version):
            self._delete()
            return False
        self.owner._visible.set()
        return True

    def _delete(self):
        self.owner._visible.clear()
        if self.added:
            self._send(NIM_DELETE, self._nid())
            self.added = False

    def _menu(self, x, y):
        if self.in_menu or self.owner._stop.is_set():
            return
        menu = self.user.CreatePopupMenu()
        if not menu:
            return
        self.in_menu = True
        try:
            for command, label in COMMANDS:
                if command == QUIT and not self.user.AppendMenuW(menu, 0x800, 0, None):
                    return
                flags = 8 if command == CLIPBOARD and self.owner.actions.clipboard_checked() else 0
                if not self.user.AppendMenuW(menu, flags, command, label):
                    return
            self.user.SetMenuDefaultItem(menu, OPEN, 0)
            if (x, y) == (-1, -1):
                point = W.POINT()
                if self.user.GetCursorPos(C.byref(point)):
                    x, y = point.x, point.y
            self.user.SetForegroundWindow(self.hwnd)
            command = self.user.TrackPopupMenuEx(menu, 0x100 | 0x80 | 2, x, y, self.hwnd, None)
            self.user.PostMessageW(self.hwnd, 0, 0, 0)
            if command:
                self.owner.dispatch(command)
            if self.added:
                self._send(NIM_SETFOCUS, self._nid())
        finally:
            self.in_menu = False
            self.user.DestroyMenu(menu)

    def _tick(self):
        if self.owner._stop.is_set():
            if self.in_menu:
                self.user.EndMenu()
            else:
                self.user.PostQuitMessage(0)
            return
        if not self.added:
            self.retry_ticks += 1
            if self.retry_ticks >= 10:
                self.retry_ticks = 0
                self._add()
        if self.added:
            try:
                message, title = self.owner._notifications.get_nowait()
            except queue.Empty:
                return
            nid = self._nid(NIF_INFO)
            nid.szInfo, nid.szInfoTitle, nid.dwInfoFlags = message, title, 1
            self._send(NIM_MODIFY, nid)

    def _window_proc(self, hwnd, message, wparam, lparam):
        try:
            if message == WM_TIMER and wparam == 1:
                self._tick()
                return 0
            if message == self.taskbar_created:
                # Explorer/DPI changes may invalidate the previous icon.
                # Delete first in case the old icon survived, then re-add.
                self._delete()
                self._add()
                return 0
            if message == WM_TRAY:
                event, icon_id, x, y = decode_callback(wparam, lparam)
                if icon_id == ICON_ID and self.added:
                    if event in (NIN_SELECT, NIN_KEYSELECT):
                        self.owner.dispatch(OPEN)
                    elif event == WM_CONTEXTMENU:
                        self._menu(x, y)
                return 0
            if message == WM_DESTROY:
                self.user.PostQuitMessage(0)
                return 0
        except Exception:
            LOG.exception("Rapido tray message failed")
            return 0
        return self.user.DefWindowProcW(hwnd, message, wparam, lparam)

    def run(self):
        try:
            # Load a fixed application ICO, not a user-supplied image or downloaded path.
            self.icon = self.user.LoadImageW(None, str(self.owner.icon_path), 1, 0, 0, 0x10 | 0x40)
            if not self.icon:
                raise C.WinError(C.get_last_error())
            wc = self.WNDCLASS()
            wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = self.callback, self.instance, self.name
            if not self.user.RegisterClassW(C.byref(wc)):
                raise C.WinError(C.get_last_error())
            self.registered = True
            # Hidden top-level window, not HWND_MESSAGE: receives TaskbarCreated broadcasts.
            self.hwnd = self.user.CreateWindowExW(0, self.name, "Rapido notification", 0,
                                                  0, 0, 0, 0, None, None, self.instance, None)
            if not self.hwnd or not self.user.SetTimer(self.hwnd, 1, 100, None):
                raise C.WinError(C.get_last_error())
            if self.owner._stop.is_set() or not self._add():
                raise RuntimeError("Shell refused the notification icon")
            self.owner._ready.set()
            msg = W.MSG()
            while True:
                result = self.user.GetMessageW(C.byref(msg), None, 0, 0)
                if result == -1:
                    raise C.WinError(C.get_last_error())
                if result == 0:
                    break
                self.user.TranslateMessage(C.byref(msg))
                self.user.DispatchMessageW(C.byref(msg))
        finally:
            self._delete()
            if self.hwnd:
                self.user.KillTimer(self.hwnd, 1)
                self.user.DestroyWindow(self.hwnd)
            if self.registered:
                self.user.UnregisterClassW(self.name, self.instance)
            if self.icon:
                self.user.DestroyIcon(self.icon)


def probe_packaged_icon(icon_path):
    """Test the real Win32 hidden-window lifecycle in frozen self-test mode.

    A local shell fixture avoids relying on the runner's Explorer session.
    This is *not* evidence of real taskbar UI or notification presentation.
    """
    calls = []
    def shell(action, _pointer):
        calls.append(action)
        return 1
    noop = lambda: None
    tray = NativeTray(icon_path, TrayActions(noop, noop, noop, noop, lambda: False, noop),
                      session_factory=lambda owner: _Win32Session(owner, shell_notify=shell))
    try:
        tray.start()
        return tray.stop() and calls == [NIM_ADD, NIM_SETVERSION, NIM_DELETE]
    finally:
        tray.stop()
