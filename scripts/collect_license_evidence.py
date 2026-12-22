"""Collect installed-distribution license evidence, not a compliance verdict.

This intentionally inventories the build environment, including build/test tools.
It does not claim every package is shipped or cover all bundled native binaries.
No package code is imported; URLs, absolute host paths and environment variables
are not exported. Unsafe metadata paths are recorded as problems, never copied.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib import metadata
import json
from pathlib import Path, PurePosixPath
import platform
import re
import sys

MAX_LICENSE_BYTES = 1024 * 1024
PROXY_TOOLS_MODULE_SHA256 = "d1539d95e1a713c068ca81d42e047b2c76568964cf277596d4e19efb22f476be"
PROXY_TOOLS_LICENSE_SHA256 = "a428fb8a2e762af3eb0a6edbbb88e9b42ccfee80fd9b423958bcacf9b9abbfe4"
PROXY_TOOLS_SOURCE = "https://github.com/jtushman/proxy_tools/blob/db43f1e35d4f90a65c5a4d56d9e9af88212ec6e6/LICENSE.txt"

WEBVIEW2_SDK_FILES = {'webview/lib/Microsoft.Web.WebView2.Core.dll': '8219a3135436c147f8eb02fb831e99596103eebc18b6d7b794ca93f4c67018a2',
 'webview/lib/Microsoft.Web.WebView2.WinForms.dll': 'c48f8d729dc531288d2c53a6241effe7922ed1b947850b2442008a945c098c48',
 'webview/lib/runtimes/win-arm64/native/WebView2Loader.dll': '0937030efc718f3da77c5e0978fb5046e381d0bb7b01acaad31a535a1b588a33',
 'webview/lib/runtimes/win-x64/native/WebView2Loader.dll': 'eb5335edeaa6f2122c044e82aab2351dc8c9b4e0fe5e578c71922fb61be285e7',
 'webview/lib/runtimes/win-x86/native/WebView2Loader.dll': '04814b2c59314c6452d61b821a4a3a5c5f8e8577b55b985f6a7a4b59f8907ec5'}
WEBVIEW2_SDK_TEXTS = {'LICENSE.txt': '0af8f1b807512aae39c2ac1aa4d0cae65cabecb6fd554b8439a5162a0d6eca55',
 'NOTICE.txt': '106423785c5b7eba0a8e61d1837f2132e9c828e20ad530f565d981c1df60dd90'}
WEBVIEW2_SDK_SOURCE = 'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.3856.49/microsoft.web.webview2.1.0.3856.49.nupkg'

# Copyleft packages whose exact installed source files were compared with the
# upstream tagged commit. Notices are copied only for that identity (LF hashes).
SOURCE_NOTICES = {
    ("pystray", "0.19.5"): {
        "folder": "pystray-0.19.5",
        "texts": {"SOURCE.md": None},
        "files": {'pystray/__init__.py': 'c8e2b76aef6862992334eca1cc88b319b70db64dc9a391ea41c55a675c1fc20d',
                  'pystray/_appindicator.py': '538439ba1f43967845690a6d50941407a9d19bee3915664a5e552fbcab755f36',
                  'pystray/_base.py': 'd964e3ae1f62238cdc96411491ad8b2844690523f1ac9ef68bfa2d3376f22b7e',
                  'pystray/_darwin.py': 'fdc51dfe2bbdce148dc4d111644f3b7c0a437f5ffcfb77fb5acadc36b86bea3a',
                  'pystray/_dummy.py': '61cf5fc0f443692d9e29a6368d4b320757fb4a6a0601be5f46bcb9d06ca20f0c',
                  'pystray/_gtk.py': 'a38d619ad380bfd0dfe35ed4dcf946e2de2fe09264617fddca8088f2c5426060',
                  'pystray/_info.py': 'c7974beafe3d59822362f2b71f18d336d4a580826936e6382f2997198de32200',
                  'pystray/_util/__init__.py': '441f5b187d0ce1a6fc1f25f26cf384835688c3763f4dfa2e1753d65737ff84c6',
                  'pystray/_util/gtk.py': 'eeaba1b86131fe48a10f1ac1af8fcf29fb57fd49ab65fb1f42ac1c8e45e359b2',
                  'pystray/_util/notify_dbus.py': '7df75ffbc11ba85c372670501154f98c9a8a1c207d938009e3654553982f4835',
                  'pystray/_util/win32.py': '4a3c2d0c81040632f2fb1777644ba8214d58eec1861343a8ce2ca205366d3dff',
                  'pystray/_win32.py': 'de4a968ac1cd519291fde5b13716446a8e5bd8805ab4d9e428ea2e3d66f37fb5',
                  'pystray/_xorg.py': '01d5a1e99a9611986aa91add5dce60a30adddd01210d7bbdc4741764a1b74dda'},
    },
    ("certifi", "2026.10.19"): {
        "folder": "certifi-2026.10.19",
        "texts": {"SOURCE.md": None,
                  "MPL-2.0.txt": "3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04"},
        "files": {'certifi/__init__.py': 'f8ccfc10235998c7edd340f2f305b5f3d71aed978aea82a02af30d7877bee902',
                  'certifi/__main__.py': 'c410688fdd394d45812d118034e71fee88ba7beddd30fe1c1281bd3b232cd758',
                  'certifi/cacert.pem': '50f79f98dac192b20dbf73f35c56f0b0c557ab267ff5199d1117cc1180b70785',
                  'certifi/core.py': '5c55f2727746e697f7edac9e17c377d8752e0da7ecca191531b3b80403d61dad',
                  'certifi/py.typed': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'},
    },
    # Native extension modules: raw bytes, matched to the official PyPI wheel.
    ("pillow", "13.0.0"): {
        "folder": "pillow-13.0.0",
        "binary": True,
        "texts": {"NOTICE.md": None},
        "files": {'PIL/_avif.cp314-win_amd64.pyd': '5a11e1e5a381572355e3ecbcf65ff5a9f4a9876f65c7264a530a3b4d08fbe9e6',
                  'PIL/_imaging.cp314-win_amd64.pyd': '9ca27b1a45178437d9b57e0d3024ed535226f5150ff16fd2363d90171856f0d8',
                  'PIL/_imagingcms.cp314-win_amd64.pyd': '358c2378268f96e283c590e45a4c8864df0f5400814f1b84e555336a15484ee3',
                  'PIL/_imagingft.cp314-win_amd64.pyd': 'c999b975a2504bd79543167d9bf3b777041983296c49ab2b8b69328c2a002fe9',
                  'PIL/_imagingmath.cp314-win_amd64.pyd': '6741c4567501c127f78b41814e4bb9f748f4883c9bba4e1d536bae91df239746',
                  'PIL/_imagingmorph.cp314-win_amd64.pyd': '8a37f56a4eac2d1f8b34b6a62935b4701b7165b9a4237bc63a1cc01b802c224c',
                  'PIL/_imagingtk.cp314-win_amd64.pyd': 'b4e95439db8008cdede934b11ae8984b48ebf658140cb243d48fe5751dd7b96e',
                  'PIL/_webp.cp314-win_amd64.pyd': '0a52c832b08413721f0bb09b7bdd496ef7b10e5e22a27e64a756f7daa184b425'},
    },
    # Rust crates statically linked into the native module; texts are named by
    # their SHA-256 and indexed in crates.json.
    ("pydantic-core", "2.50.1"): {
        "folder": "pydantic_core-2.50.1",
        "binary": True,
        "texts": {"NOTICE.md": None, "crates.json": None},
        "text_dir": "texts",
        "files": {'pydantic_core/_pydantic_core.cp314-win_amd64.pyd': '9d4534cf8f8bd35b7f5c2e5477c6e1082661b53a7e1930666246ab1375874ff4'},
    },
    # libffi compiled statically from cffi's bundled src/c/libffi_x86_x64.
    ("cffi", "2.1.1"): {
        "folder": "cffi-2.1.1",
        "binary": True,
        "texts": {"NOTICE.md": None,
                  "LIBFFI-NOTICES.txt": "66c393b49ba03bc33586b2380894580c6d2536e0cc93f8f5c64428f6715a746b"},
        "files": {'_cffi_backend.cp314-win_amd64.pyd': '9e99b2184c60f21a88cafc374386ded3559e8694ed7cf111f2869e066d303334'},
    },
    # Interop assemblies committed in the pywebview repository (not WebView2 SDK).
    ("pywebview", "6.2.1"): {
        "folder": "pywebview-6.2.1",
        "binary": True,
        "texts": {"WEBBROWSERINTEROP.md": None},
        "files": {'webview/lib/WebBrowserInterop.x64.dll': 'f6a646470f0e1058224a52e8e2e217501dca46939b30bfc9a5dd4dcdd43f088d',
                  'webview/lib/WebBrowserInterop.x86.dll': '4e527297fbea7c5a0419f3a6af307c2681787beb0bf0ef3fea849a7fd85a08dc'},
    },
}
SOURCE_NOTICE_PACKAGES = {"pystray", "certifi", "pillow", "pydantic-core", "cffi", "pywebview"}

# Notices of components compiled into the official Windows Python build that
# its LICENSE.txt does not reproduce. Selected by interpreter version only.
PYTHON_NOTICE_VERSION = "3.14.11"
PYTHON_NOTICE_FOLDER = "cpython-3.14.11-windows"
PYTHON_NOTICE_TEXTS = {"NOTICE.md": None,
                       "license.rst": "8a7329b25131f64b2bea284155f0824876b1af9f4a2f970e6335751d97dfa6dd",
                       "HACL-LICENSE.txt": "964361468338dbed9e90e896e2f6312140a0ad79ba503df884e0c7a2288b4087",
                       "ZLIB-NG-LICENSE.md": "6c9f0d975b41afaa34d22f55bb8986ce69e5cb7ad327cb2b28820cd425edf5ee",
                       "ZSTD-LICENSE.txt": "7055266497633c9025b777c78eb7235af13922117480ed5c674677adc381c9d8",
                       "OPENSSL-LICENSE.txt": "7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a"}


def _supplement_known_missing_text(dist, root, output, item):
    # The published 0.1.0 sdist omits LICENSE. Its module says BSD while its
    # packaging metadata says MIT. Preserve authentic upstream text and report
    # the discrepancy; do not invent an attribution or resolve the legal issue.
    if re.sub(r"[-_.]+", "-", item["name"]).lower() != "proxy-tools" or item["version"] != "0.1.0":
        return
    try:
        module = Path(dist.locate_file("proxy_tools/__init__.py"))
        module.resolve().relative_to(root)
        with module.open("rb") as stream:
            data = stream.read(MAX_LICENSE_BYTES + 1)
        if hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() != PROXY_TOOLS_MODULE_SHA256:
            raise ValueError("Different module identity")
        original = Path(__file__).resolve().parents[1] / "packaging/licenses/proxy_tools-0.1.0/LICENSE.txt"
        data = original.read_bytes()
        # A Windows checkout may convert line endings; preserve textual identity.
        data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != PROXY_TOOLS_LICENSE_SHA256:
            raise ValueError("Different supplemental license identity")
    except (OSError, ValueError):
        item["problems"].append("supplemental-license-identity-unverified")
        return
    target = "packages/proxy-tools/UPSTREAM-LICENSE.txt"
    destination = output / target
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    item["files"].append({"path": target, "sha256": hashlib.sha256(data).hexdigest(),
                          "source": PROXY_TOOLS_SOURCE,
                          "installed_module_sha256_lf": PROXY_TOOLS_MODULE_SHA256})
    item["problems"].append("upstream-BSD-text-supplemented-metadata-MIT-review-required")



def _supplement_webview2_sdk(dist, root, output, item):
    if re.sub(r"[-_.]+", "-", item["name"]).lower() != "pywebview":
        return
    try:
        if item["version"] != "6.2.1":
            raise ValueError("Unreviewed SDK carrier version")
        for relative, expected in WEBVIEW2_SDK_FILES.items():
            source = Path(dist.locate_file(relative))
            source.resolve().relative_to(root)
            with source.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError("Different SDK file identity")
        originals = Path(__file__).resolve().parents[1] / "packaging/licenses/Microsoft.Web.WebView2-1.0.3856.49"
        texts = {}
        for name, expected in WEBVIEW2_SDK_TEXTS.items():
            data = (originals / name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("Different SDK text identity")
            texts[name] = data
    except (OSError, ValueError):
        item["problems"].append("webview2-sdk-notice-identity-unverified")
        return
    for name, data in texts.items():
        target = "packages/pywebview/Microsoft.Web.WebView2-1.0.3856.49/" + name
        destination = output / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        item["files"].append({"path": target, "sha256": hashlib.sha256(data).hexdigest(),
                              "source": WEBVIEW2_SDK_SOURCE + "!/" + name,
                              "component": "Microsoft.Web.WebView2 1.0.3856.49"})
    item["supplemental_components"] = [{"name": "Microsoft.Web.WebView2", "version": "1.0.3856.49",
        "source": WEBVIEW2_SDK_SOURCE, "complete_legal_review": False,
        "matched_installed_files": [{"path": p, "sha256": h} for p, h in WEBVIEW2_SDK_FILES.items()]}]


def _supplement_source_notice(dist, root, output, item):
    canonical = re.sub(r"[-_.]+", "-", item["name"]).lower()
    if canonical not in SOURCE_NOTICE_PACKAGES:
        return
    # A different version or modified source needs a new upstream comparison.
    reviewed = SOURCE_NOTICES.get((canonical, item["version"]))
    sources = {}
    try:
        if reviewed is None:
            raise ValueError("Unreviewed copyleft package version")
        for relative, expected in reviewed["files"].items():
            source = Path(dist.locate_file(relative))
            source.resolve().relative_to(root)
            with source.open("rb") as stream:
                if reviewed.get("binary"):
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                else:
                    data = stream.read(MAX_LICENSE_BYTES + 1)
                    if len(data) > MAX_LICENSE_BYTES:
                        raise ValueError("Oversized source file")
                    digest = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
                    sources[relative] = data
            if digest != expected:
                raise ValueError("Different installed source identity")
        originals = Path(__file__).resolve().parents[1] / "packaging/licenses" / reviewed["folder"]
        texts = {}
        for name, expected in reviewed["texts"].items():
            data = (originals / name).read_bytes().replace(b"\r\n", b"\n")
            if not data or (expected is not None and hashlib.sha256(data).hexdigest() != expected):
                raise ValueError("Different notice text identity")
            texts[name] = data
        if reviewed.get("text_dir"):
            # Self-certifying names: content hash must match, and the folder
            # must hold exactly the texts referenced by the crate index.
            index = json.loads(texts["crates.json"])
            referenced = {digest for crate in index["crates"] for digest in crate["license_files"].values()}
            present = set()
            for path in (originals / reviewed["text_dir"]).iterdir():
                data = path.read_bytes().replace(b"\r\n", b"\n")
                digest = hashlib.sha256(data).hexdigest()
                if path.name != digest + ".txt":
                    raise ValueError("Different notice text identity")
                present.add(digest)
                texts[f"{reviewed['text_dir']}/{path.name}"] = data
            if not referenced or present != referenced:
                raise ValueError("Incomplete or unexpected notice texts")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        item["problems"].append("source-notice-identity-unverified")
        return
    for name, data in texts.items():
        target = f"packages/{canonical}/{reviewed['folder']}/{name}"
        destination = output / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        item["files"].append({"path": target, "sha256": hashlib.sha256(data).hexdigest(),
                              "kind": "source-notice"})
    # Ship the verified source itself (LGPL/MPL) so recipients do not depend
    # on an upstream server staying available. Bytes are copied as installed.
    for relative, data in sources.items():
        target = f"source/{reviewed['folder']}/{relative}"
        destination = output / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        item["files"].append({"path": target, "sha256": hashlib.sha256(data).hexdigest(),
                              "kind": "verified-source"})
    item["source_notice"] = {"matched_installed_files": len(reviewed["files"]),
                             "shipped_source_files": len(sources),
                             "complete_legal_review": False}


def _check_bootloader_exception(output, item):
    # The PyInstaller bootloader is linked into both shipped executables. Its
    # GPL-2.0-or-later text is acceptable only with the bootloader exception.
    if re.sub(r"[-_.]+", "-", item["name"]).lower() != "pyinstaller":
        return
    for entry in item["files"]:
        try:
            if b"Bootloader Exception" in (output / entry["path"]).read_bytes():
                item["bootloader_exception_text"] = entry["path"]
                return
        except OSError:
            continue
    item["problems"].append("pyinstaller-bootloader-exception-text-missing")


def _python_notices(output, version):
    # Another interpreter version needs a new upstream comparison.
    if version != PYTHON_NOTICE_VERSION:
        return {"collected": False, "problem": "python-incorporated-notices-unreviewed-version"}
    originals = Path(__file__).resolve().parents[1] / "packaging/licenses" / PYTHON_NOTICE_FOLDER
    texts = {}
    try:
        for name, expected in PYTHON_NOTICE_TEXTS.items():
            data = (originals / name).read_bytes().replace(b"\r\n", b"\n")
            if not data or (expected is not None and hashlib.sha256(data).hexdigest() != expected):
                raise ValueError("Different notice text identity")
            texts[name] = data
    except (OSError, ValueError):
        return {"collected": False, "problem": "python-incorporated-notices-identity-unverified"}
    files = []
    for name, data in texts.items():
        target = f"python/{PYTHON_NOTICE_FOLDER}/{name}"
        destination = output / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        files.append({"path": target, "sha256": hashlib.sha256(data).hexdigest()})
    return {"collected": True, "files": files, "complete_legal_review": False}


def _license_path(record):
    parts = PurePosixPath(str(record).replace("\\", "/")).parts
    if not parts:
        return False
    name = parts[-1].lower()
    return (name.startswith(("license", "licence", "copying", "notice")) or
            "licenses" in (part.lower() for part in parts[:-1]))


def collect(output, *, distributions=None, python_license=None):
    output = Path(output)
    # Refuse to merge evidence with stale files from an earlier build.
    output.mkdir(parents=True, exist_ok=False)
    packages = []
    seen = set()
    distributions = metadata.distributions() if distributions is None else distributions
    for dist in sorted(distributions, key=lambda d: (d.metadata.get("Name", "").lower(), d.version)):
        name = dist.metadata.get("Name", "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
            raise ValueError("Invalid distribution name in license evidence")
        canonical = re.sub(r"[-_.]+", "-", name).lower()
        if canonical in seen:
            raise ValueError("Ambiguous duplicate distribution in build environment")
        seen.add(canonical)
        item = {"name": name, "version": dist.version,
                "license_expression": dist.metadata.get("License-Expression", ""),
                "license_metadata": dist.metadata.get("License", ""),
                "files": [], "problems": []}
        root = Path(dist.locate_file("")).resolve()
        for record in sorted(dist.files or [], key=str):
            if not _license_path(record):
                continue
            relative = PurePosixPath(str(record).replace("\\", "/"))
            if relative.is_absolute() or ".." in relative.parts or any(":" in part for part in relative.parts):
                item["problems"].append("unsafe-license-path")
                continue
            try:
                source = Path(dist.locate_file(record))
                source.resolve().relative_to(root)
                with source.open("rb") as stream:
                    data = stream.read(MAX_LICENSE_BYTES + 1)
                if len(data) > MAX_LICENSE_BYTES:
                    item["problems"].append("oversized-license-file")
                    continue
            except (OSError, ValueError):
                item["problems"].append("unreadable-or-external-license-file")
                continue
            target = Path("packages", canonical, *relative.parts)
            destination = output / target
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            item["files"].append({"path": target.as_posix(),
                                  "sha256": hashlib.sha256(data).hexdigest()})
        if not item["files"]:
            _supplement_known_missing_text(dist, root, output, item)
        if not item["files"]:
            item["problems"].append("license-text-not-collected")
        _supplement_webview2_sdk(dist, root, output, item)
        _supplement_source_notice(dist, root, output, item)
        _check_bootloader_exception(output, item)
        packages.append(item)

    python_license = Path(python_license) if python_license is not None else Path(sys.base_prefix) / "LICENSE.txt"
    interpreter = {"version": platform.python_version(), "license_collected": False}
    try:
        data = python_license.read_bytes()
        if not data or len(data) > MAX_LICENSE_BYTES:
            raise ValueError("Invalid interpreter license size")
        (output / "Python-LICENSE.txt").write_bytes(data)
        interpreter.update(license_collected=True, path="Python-LICENSE.txt",
                           sha256=hashlib.sha256(data).hexdigest())
    except (OSError, ValueError):
        interpreter["problem"] = "python-license-not-collected"
    interpreter["incorporated_notices"] = _python_notices(output, interpreter["version"])

    report = {"schema": 1, "scope": "installed-build-environment",
              "compliance_verified": False, "python": interpreter, "packages": packages}
    (output / "inventory.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "README.txt").write_text(
        "Third-party license evidence\n\n"
        "Scope: installed build environment, including build and test tools.\n"
        "inventory.json records versions, metadata, copied license texts and their SHA-256 hashes.\n"
        "It is not an exact inventory of shipped modules or a license compatibility verdict.\n"
        "Native libraries, runtimes, notices and redistribution obligations still require review.\n"
        "Missing license text or unsafe/unreadable metadata paths are reported, not silently treated as compliant.\n",
        encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = collect(args.output)
    print(f"License evidence collected for {len(report['packages'])} installed distributions; compliance review remains required.")
    if any("webview2-sdk-notice-identity-unverified" in p["problems"] for p in report["packages"]):
        raise SystemExit("WebView2 SDK notices unverified: review carrier/version/binary/text identity before building")
    if any("source-notice-identity-unverified" in p["problems"] for p in report["packages"]):
        raise SystemExit("LGPL/MPL source notices unverified: compare the installed version with upstream before building")
    shipped = {re.sub(r"[-_.]+", "-", p["name"]).lower(): p for p in report["packages"]}
    # certifi remains mandatory. Preserve the LGPL source check for any legacy
    # environment containing pystray; Windows CI explicitly forbids it.
    for name in ("certifi",) + (("pystray",) if "pystray" in shipped else ()):
        if not shipped.get(name, {}).get("source_notice", {}).get("shipped_source_files"):
            raise SystemExit(f"{name} source files not shipped: refusing an LGPL/MPL bundle without source")
    if "bootloader_exception_text" not in shipped.get("pyinstaller", {}):
        raise SystemExit("PyInstaller bootloader exception text missing: refusing to ship its bootloader without it")
    if not report["python"]["incorporated_notices"]["collected"]:
        raise SystemExit("Python incorporated-component notices unverified: review the interpreter version before building")
    if not report["python"]["license_collected"]:
        raise SystemExit("Python interpreter license missing: refusing an incomplete evidence bundle")


if __name__ == "__main__":
    main()
