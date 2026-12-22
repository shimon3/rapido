# Native Windows tray experiment

Status: isolated non-publishing candidate; no release or manual acceptance.
The prior Windows candidate was blocked by CVE-2026-137940; Pillow was used
for the built-in tray PNG, and pystray implemented the notification area menu.
The Windows implementation replaces both with CPython ctypes calls to the
Windows shell and user APIs. It loads the existing fixed Rapido ICO.

## Behavior to verify

| Feature | Intended behavior / test |
| --- | --- |
| Left click / keyboard activation | Open and restore main Rapido window |
| Right-click / keyboard context menu | Open, Resume all, Pause all, clipboard toggle (checked), Quit |
| Close main window | Hide only if native tray is available; notify once |
| Start with Windows | Existing --tray behavior; show window if native tray is unavailable |
| Restart Explorer / taskbar DPI change | Re-register the icon; retry while unavailable |
| Exit | Remove icon, destroy menu/window/icon resources, stop application |
| No explorer shell | Do not hide main window indefinitely |
| Build inventory | No Pillow, Pystray or six; exact remaining pins and active advisories checked |
| Payload | No retired import roots, native decoders, or known retired files |

Local fixtures verify menu action routing, shutdown and startup failure, queue
bounds, dependency/payload reintroduction rejection and application wiring.
Windows CI tests use a real hidden window with a shell fixture, real shell
registration when Explorer is available, and a frozen executable icon/Win32
lifecycle probe with a shell fixture. They do not click the production tray
or demonstrate visible balloon presentation. Before merging, exercise the
above features and active downloads on clean Windows 10 and 11 VMs, including
Explorer restart, multi-monitor/DPI, keyboard, startup, uninstall and portable
coexistence, with the exact reviewed candidate.

No new external dependency or new network/IPC endpoint. The existing
same-user Windows trust boundary (#26), signing, license and release review
are unchanged. Notification visibility depends on Windows settings; no
attempt is made to bypass Do Not Disturb. No assumption of security or license
clearance from removing these packages alone.

References: Microsoft's NOTIFYICONDATAW and Taskbar documentation:
https://learn.microsoft.com/en-us/windows/win32/api/shellapi/ns-shellapi-notifyicondataw
https://learn.microsoft.com/en-us/windows/win32/shell/taskbar
Upstream advisory:
https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
