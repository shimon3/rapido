"""Native tray behavior, isolated Win32 CI fixtures and removal policy."""
import ast
import ctypes
import os
from pathlib import Path
import threading
import time
import types
import unittest
from unittest.mock import patch

from windows_tray import (NativeTray, TrayActions, _Win32Session, _bounded_text,
                          decode_callback, COMMANDS, OPEN, RESUME, PAUSE, CLIPBOARD, QUIT,
                          WM_TRAY, NIN_SELECT, NIN_KEYSELECT, ICON_ID,
                          NIM_ADD, NIM_DELETE, NIM_MODIFY, NIM_SETVERSION)
from scripts.check_tray_dependencies import verify
from scripts.collect_payload_evidence import reject_removed_tray_payload

ROOT = Path(__file__).resolve().parents[1]
WINDOWS_CI = os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true"


def wait_until(predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(.01)
    return bool(predicate())


class FakeSession:
    def __init__(self, owner):
        self.owner = owner

    def run(self):
        self.owner._visible.set()
        self.owner._ready.set()
        self.owner._stop.wait(5)


class TrayTests(unittest.TestCase):
    def actions(self):
        events = []
        return events, TrayActions(*(lambda name=name: events.append(name)
                           for name in ("open", "resume", "pause", "toggle")),
                           lambda: False, lambda: events.append("quit"))

    def test_labels_and_version4_coordinates(self):
        self.assertEqual([command for command, _ in COMMANDS], [OPEN, RESUME, PAUSE, CLIPBOARD, QUIT])
        self.assertEqual(dict(COMMANDS)[CLIPBOARD], "Surveiller le presse-papiers")
        self.assertEqual(decode_callback((10 << 16) | 0xfffe, (1 << 16) | NIN_KEYSELECT),
                         (NIN_KEYSELECT, 1, -2, 10))
        self.assertEqual(len(_bounded_text("😀" * 250, 63).encode("utf-16-le")) // 2, 62)
        self.assertNotIn("\0", _bounded_text("a\0b", 4))

    def test_menu_actions_serial_and_quit(self):
        events, actions = self.actions()
        tray = NativeTray("unused.ico", actions, session_factory=FakeSession).start()
        self.addCleanup(tray.stop)
        self.assertTrue(tray.available)
        self.assertTrue(tray.notify("Rapido continue", "Rapido"))
        self.assertEqual(tray._notifications.get_nowait(), ("Rapido continue", "Rapido"))
        tray.dispatch(99)
        for command in (OPEN, RESUME, PAUSE, CLIPBOARD):
            tray.dispatch(command)
        self.assertTrue(wait_until(lambda: len(events) == 4))
        self.assertEqual(events, ["open", "resume", "pause", "toggle"])
        tray.dispatch(QUIT)
        self.assertTrue(wait_until(lambda: events[-1] == "quit"))
        self.assertTrue(tray.stop())
        tray.dispatch(OPEN)
        self.assertFalse(tray.notify("after stop"))
        self.assertEqual(events, ["open", "resume", "pause", "toggle", "quit"])

    def test_quit_is_not_dropped_when_queue_full(self):
        events, actions = self.actions()
        gate = threading.Event()
        actions = TrayActions(lambda: gate.wait(2), actions.resume, actions.pause,
                              actions.toggle_clipboard, actions.clipboard_checked, actions.quit)
        tray = NativeTray("unused.ico", actions, session_factory=FakeSession).start()
        self.addCleanup(tray.stop)
        tray.dispatch(OPEN)
        for _ in range(40):
            tray.dispatch(RESUME)
        tray.dispatch(QUIT)
        gate.set()
        self.assertTrue(wait_until(lambda: "quit" in events))

    def test_startup_failure_cannot_report_available(self):
        class FailingSession:
            def __init__(self, owner):
                pass
            def run(self):
                raise RuntimeError("fixture failure")
        _, actions = self.actions()
        tray = NativeTray("unused.ico", actions, session_factory=FailingSession)
        with self.assertRaisesRegex(RuntimeError, "notification-area icon unavailable"):
            tray.start()
        self.assertFalse(tray.available)
        self.assertTrue(tray.stop())

    def test_windows_app_uses_native_tray_not_legacy_images(self):
        # Extract the exact function: no app import, server or real profile.
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_tray")
        class Loop:
            def is_closed(self): return False
            def call_soon_threadsafe(self, fn): fn()
        calls = []
        manager = types.SimpleNamespace(loop=Loop(), settings={"monitor_clipboard": False},
            save_settings=lambda: calls.append("saved"),
            downloads={"1": types.SimpleNamespace(id="1", status="paused"),
                       "2": types.SimpleNamespace(id="2", status="error"),
                       "3": types.SimpleNamespace(id="3", status="completed")},
            resume=lambda id: calls.append(id))
        ns = {"IS_WINDOWS": True, "FROZEN": False, "BASE": ROOT, "manager": manager}
        exec(compile(ast.Module(body=[node], type_ignores=[]), "app.py", "exec"), ns)
        with patch("windows_tray.NativeTray") as native:
            instance = native.return_value.start.return_value
            self.assertIs(ns["run_tray"](lambda: None, lambda: None), instance)
            icon_path, actions = native.call_args.args
            self.assertEqual(icon_path, ROOT / "packaging" / "rapido.ico")
            self.assertFalse(actions.clipboard_checked())
            actions.toggle_clipboard()
            self.assertTrue(actions.clipboard_checked())
            actions.resume()
            self.assertEqual(calls, ["saved", "1", "2"])
            ns["FROZEN"] = True
            ns["run_tray"](lambda: None, lambda: None)
            self.assertEqual(native.call_args.args[0], ROOT / "rapido.ico")
            native.return_value.start.side_effect = RuntimeError("fixture no shell")
            self.assertIsNone(ns["run_tray"](lambda: None, lambda: None))
        source = (ROOT / "desktop.py").read_text(encoding="utf-8")
        self.assertIn('if tray is None or not getattr(tray, "available", True):', source)
        self.assertIn('if args.tray and (tray is None or not getattr(tray, "available", True))', source)

    def test_retired_distribution_or_import_root_fails(self):
        verify([], lambda _: None)
        for name in ("Pillow", "PyStray", "SIX"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify([types.SimpleNamespace(metadata={"Name": name})], lambda _: None)
        with self.assertRaises(ValueError):
            verify([], lambda name: object() if name == "PIL" else None)

    def test_retired_archive_modules_and_native_bytes_fail(self):
        def report():
            return {"distributions": [], "files": [], "archives": [{"modules": [], "embedded_native": []}]}
        reject_removed_tray_payload(report())
        for name in ("PIL", "PIL.ImageMath", "pystray._win32", "six"):
            r = report()
            r["archives"][0]["modules"].append({"name": name})
            with self.subTest(module=name), self.assertRaises(ValueError):
                reject_removed_tray_payload(r)
        for path in ("vendor/_imagingmath.cp314-win_amd64.pyd", "PIL/_imaging.pyd",
                     "pillow.libs/libfreetype.dll", "_internal/six.py"):
            r = report()
            r["files"].append({"path": path})
            with self.subTest(path=path), self.assertRaises(ValueError):
                reject_removed_tray_payload(r)
        r = report()
        r["archives"][0]["embedded_native"].append({"path": "vendor/_imagingmath.cp314-win_amd64.pyd"})
        with self.assertRaises(ValueError):
            reject_removed_tray_payload(r)
        r = report()
        r["distributions"].append({"name": "Pillow"})
        with self.assertRaises(ValueError):
            reject_removed_tray_payload(r)

    def test_windows_build_keeps_security_controls_and_excludes_retired_modules(self):
        workflow = (ROOT / ".github/workflows/windows.yml").read_text(encoding="utf-8")
        self.assertIn("python scripts/check_tray_dependencies.py", workflow)
        self.assertEqual(workflow.count("--exclude-module PIL --exclude-module pystray --exclude-module six"), 2)
        self.assertIn("--forbid-tray-dependencies", workflow)
        self.assertIn("python scripts/check_dependency_advisories.py", workflow)
        self.assertIn('echo "publishable=false"', workflow)
        self.assertIn('--add-data "packaging/rapido.ico;."', workflow)
        self.assertNotIn("--hidden-import pystray._win32", workflow)

    @unittest.skipUnless(WINDOWS_CI, "real Win32 fixtures require isolated GitHub Windows runner")
    def test_real_win32_window_message_loop_with_shell_fixture(self):
        events, actions = self.actions()
        shell_calls, sessions = [], []
        def shell(action, pointer):
            nid = pointer._obj
            shell_calls.append((action, nid.uVersion, nid.szInfo))
            return 1
        def session_factory(owner):
            session = _Win32Session(owner, shell_notify=shell)
            sessions.append(session)
            return session
        tray = NativeTray(ROOT / "packaging/rapido.ico", actions, session_factory=session_factory).start()
        self.addCleanup(tray.stop)
        session = sessions[0]
        self.assertEqual([c[0] for c in shell_calls[:2]], [NIM_ADD, NIM_SETVERSION])
        self.assertEqual(shell_calls[1][1], 4)
        self.assertEqual(ctypes.sizeof(session.NID), 976)  # reviewed Windows x64 layout
        self.assertTrue(session.user.PostMessageW(session.hwnd, WM_TRAY, 0, (2 << 16) | NIN_SELECT))
        self.assertTrue(session.user.PostMessageW(session.hwnd, WM_TRAY, 0, (ICON_ID << 16) | NIN_KEYSELECT))
        self.assertTrue(wait_until(lambda: events == ["open"]))
        self.assertTrue(tray.notify("fixture only", "Rapido"))
        self.assertTrue(wait_until(lambda: any(c[0] == NIM_MODIFY and c[2] == "fixture only" for c in shell_calls)))
        self.assertTrue(session.user.PostMessageW(session.hwnd, session.taskbar_created, 0, 0))
        self.assertTrue(wait_until(lambda: sum(c[0] == NIM_ADD for c in shell_calls) == 2))
        self.assertTrue(tray.stop())
        self.assertEqual(shell_calls[-1][0], NIM_DELETE)
        self.assertFalse(tray.available)

    @unittest.skipUnless(WINDOWS_CI, "actual shell fixture requires isolated GitHub Windows runner")
    def test_actual_shell_registration_when_explorer_is_available(self):
        user = ctypes.WinDLL("user32")
        user.FindWindowW.argtypes = [ctypes.wintypes.LPCWSTR, ctypes.wintypes.LPCWSTR]
        user.FindWindowW.restype = ctypes.wintypes.HWND
        if not user.FindWindowW("Shell_TrayWnd", None):
            self.skipTest("runner has no Explorer taskbar; real Win10/11 acceptance still required")
        _, actions = self.actions()
        tray = NativeTray(ROOT / "packaging/rapido.ico", actions).start()
        self.addCleanup(tray.stop)
        self.assertTrue(tray.available)
        self.assertTrue(tray.notify("Isolated CI fixture", "Rapido"))
        self.assertTrue(tray.stop())


if __name__ == "__main__":
    unittest.main()
