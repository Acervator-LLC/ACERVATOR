"""The dependency checks and the build spawn every build entry point shares.

``launch`` runs ``check_python``, ``check_and_install_deps`` and ``run_build``
for the variants it is handed, then names the folders that run added under
``dist``. ``launch_macos`` builds the same variants on the macOS runner and
brings each one's ``.app`` and ``.dmg`` back into ``dist``. The entry points at
the repository root carry no build logic of their own; each hands its variants
to ``launch`` or ``launch_macos``, and ``build_windows.ps1`` runs ``main``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import sysconfig
import tempfile
import time
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, distribution

from src._version import COMMIT_DIGITS, DIRTY_SUFFIX, UNRESOLVED_LOCAL, utc_moment
from tools.build_variants import APP_NAME, VARIANTS, sanitise
from tools.spec_common import read_acervator_version

# Every argv below runs `sys.executable` or a `shutil.which` result, so no
# bare program name is resolved through PATH at build time.
# ruff: noqa: S603

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIRNAME = "dist"
WORK_DIRNAME = "build"
PROGRAM_SUFFIX = ".exe"
PACKAGE_SUFFIX = ".pkg"
WINDOWS_BUILDER = "build_windows.ps1"
MACOS_BUILDER = "build_mac.sh"
APP_SUFFIX = ".app"
SMARTSCREEN_HELP_NAME = "IF_BLOCKED_READ_THIS.txt"
BUILDER_NAMES = ("Qt_BUILD.py", "React_BUILD.py")
MAC_BUILDER_NAMES = ("Qt_MAC_BUILD.py", "React_MAC_BUILD.py")
DMG_SUFFIX = ".dmg"

GH_EXE_NAME = "gh"
MACOS_WORKFLOW = "macos-build.yml"
MACOS_ARTIFACT = "acervator-macos"

# `gh help` documents exit 4 as authentication required; every other non-zero
# exit from `gh api` leaves the request unanswered.
GH_NOT_SIGNED_IN_EXIT = 4
GH_REACH_ENDPOINT = "rate_limit"

GH_CALL_SECONDS = 120
DOWNLOAD_SECONDS = 1800
RUN_APPEARS_SECONDS = 180
RUN_POLL_SECONDS = 15
RUN_CEILING_SECONDS = 3600
RUN_LIST_LIMIT = "30"
SECONDS_PER_MINUTE = 60

LIVE_RUN_STATES = frozenset(
    {"queued", "in_progress", "waiting", "requested", "pending"}
)

# Selects the core dependency set plus the extras `CONSUMER_EXTRAS["build"]`
# names in tools/deps.py.
CONSUMER = "build"

# The administrator prompt `add_defender_exclusion` raises waits for a click.
DEFENDER_PROMPT_SECONDS = 120

# Lines PyInstaller's bindepend.py and utils/hooks/qt/__init__.py log for a
# library it cannot resolve.
UNRESOLVED_LIBRARY_MARKS = (
    "Library not found: could not resolve",
    "failed to obtain Qt library info",
)
REFUSED_SUFFIX = "-refused"
RENAME_ATTEMPTS = 3
RENAME_WAIT_SECONDS = 2

# winnt.h IsReparseTagNameSurrogate: a symbolic link or a junction sets this bit.
REPARSE_NAME_SURROGATE = 0x20000000

_PYTHON_FLOOR = re.compile(r">=\s*(\d+)\.(\d+)")

HEADER = """
============================================================
  Acervator - Build Launcher
============================================================
"""

SMARTSCREEN_NOTICE = """
------------------------------------------------------------
  IF WINDOWS BLOCKS THE EXE:

  1. Click "More info" then "Run anyway"
     (one-time per build)

  2. OR permanently fix it:
     Settings > Privacy & Security > Windows Security
     > App & Browser Control > Smart App Control
     > Set to "Off"

  3. OR right-click the exe > Properties > Unblock > OK
------------------------------------------------------------
"""

SMARTSCREEN_HELP = """QUANTUM AUTO TRADER - IF WINDOWS BLOCKS THIS APP
=================================================

Windows SmartScreen may block this application because it is
not signed with a commercial code-signing certificate. This
is normal for self-built applications and does not indicate
a security threat.

TO RUN THE APPLICATION:

Option 1: Click "More info" then "Run anyway"
  - This works once per build

Option 2: Disable Smart App Control (permanent)
  - Open Settings
  - Go to Privacy & Security > Windows Security
  - Click App & Browser Control
  - Click Smart App Control settings
  - Set to "Off"
  - Note: This cannot be re-enabled without resetting Windows

Option 3: Unblock the exe file
  - Right-click Acervator.exe
  - Select Properties
  - Check "Unblock" at the bottom
  - Click OK

Option 4: Add Defender exclusion (done automatically by build)
  - The build script attempts to add this folder to
    Windows Defender exclusions. If it failed, you can
    add it manually:
  - Open Windows Security > Virus & Threat Protection
  - Click Manage Settings under Virus & Threat Protection Settings
  - Scroll to Exclusions > Add or Remove Exclusions
  - Add this folder as an exclusion
"""

GATEKEEPER_NOTICE = """
------------------------------------------------------------
  IF macOS REFUSES TO OPEN THE APP:

  The bundle carries no Apple Developer signature, so
  Gatekeeper blocks a double-click the first time.

  On macOS 15 and later:
  1. Open System Settings
  2. Choose Privacy & Security
  3. Click Open Anyway, then confirm

  On macOS 14 and earlier:
  1. Right-click (or Control-click) the .app
  2. Choose Open
  3. Choose Open again in the dialog

  That is once per build. Later launches open normally.
------------------------------------------------------------
"""


NOT_SIGNED_IN_NOTICE = """
------------------------------------------------------------
  YOU ARE NOT SIGNED IN TO GITHUB

  The Mac build runs on GitHub's macOS computers, so this
  needs you signed in.

  1. Open a terminal
  2. Run:  gh auth login
  3. Choose GitHub.com, then HTTPS, then log in with a browser
  4. Double-click this builder again
------------------------------------------------------------
"""

NO_ANSWER_NOTICE = """
------------------------------------------------------------
  GITHUB DID NOT ANSWER

  The Mac build runs on GitHub's macOS computers, so this
  needs a working internet connection.

  1. Check the connection
  2. Double-click this builder again
------------------------------------------------------------
"""

DISK_IMAGE_NOTICE = """
  On a Mac, open the .dmg. A .dmg keeps the file permissions
  a Mac needs; the .app folder beside it is downloaded as
  plain files and does not.
"""

COMMIT_GAP_NOTICE = """
------------------------------------------------------------
  THE MAC BUILD IS NOT BUILDING YOUR COPY

  GitHub builds the commit its own copy of this branch holds,
  and yours holds a different one. The Mac build will carry a
  different build number from the Windows build.

  1. Push this branch to GitHub
  2. Double-click this builder again
------------------------------------------------------------
"""


class MacBuildError(RuntimeError):
    """Carries the one line ``launch_macos`` prints when a step cannot go on."""


@dataclass(frozen=True)
class InstallProcess:
    """A process, other than this one, that maps ``files`` under this install.

    An empty ``files`` means Windows refused to list the modules of ``pid``.
    """

    pid: int
    image: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class Change:
    """One distribution ``pip install`` writes at ``version``, over ``installed``."""

    name: str
    version: str
    installed: str | None


def required_python() -> tuple[int, int]:
    """Return the ``requires-python`` lower bound pyproject.toml states.

    A source stating no ``>=`` bound raises ``DependencySourceError``.
    """
    from tools.deps import DependencySourceError, load_project

    declared = str(load_project().get("requires-python", ""))
    bound = _PYTHON_FLOOR.search(declared)
    if bound is None:
        raise DependencySourceError(
            f"pyproject.toml states no requires-python lower bound: {declared!r}"
        )
    return int(bound.group(1)), int(bound.group(2))


def check_python() -> bool:
    """Report whether the running interpreter meets ``required_python``."""
    from tools.deps import DependencySourceError

    print(f"  Python: {sys.version}")
    try:
        floor = required_python()
    except DependencySourceError as exc:
        print(f"\n  ERROR: {exc}")
        print("  pyproject.toml is the only interpreter source. Restore it.")
        return False
    if sys.version_info < floor:
        print(f"\n  ERROR: Python {floor[0]}.{floor[1]} or higher is required.")
        print("  Download from https://www.python.org/downloads/")
        return False
    print(f"  Path:   {sys.executable}")
    return True


def check_pip() -> bool:
    """Ensure pip is available, installing it through ensurepip when it is not."""
    result = subprocess.run(
        [sys.executable, "-m", "pip", "--version"],
        capture_output=True,
    )
    if result.returncode == 0:
        return True
    print("\n  pip not found. Installing...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "ensurepip", "--upgrade"],
            stdout=subprocess.DEVNULL,
        )
        return True
    except subprocess.CalledProcessError as exc:
        print(f"  ERROR: Could not install pip: {exc}")
        print("  Manual fix: python -m ensurepip --upgrade")
        return False


def install_folders() -> tuple[str, tuple[str, ...]]:
    """Return ``sys.prefix`` and the purelib and platlib folders pip writes into."""
    paths = sysconfig.get_paths()
    written = tuple(dict.fromkeys(paths[key] for key in ("purelib", "platlib")))
    return sys.prefix, written


def _folded(path: str) -> str:
    """Return ``path`` made absolute and folded by ``os.path.normcase``."""
    return os.path.normcase(os.path.abspath(path))


def _inside(path: str, folded_folders: tuple[str, ...]) -> bool:
    """Report whether ``path`` lies in one of ``folded_folders``, each ``_folded``."""
    folded = _folded(path)
    return any(
        folded == folder or folded.startswith(folder + os.sep)
        for folder in folded_folders
    )


def _ancestors(table: dict[int, tuple[int, str]], pid: int) -> set[int]:
    """Return the ids of ``pid``'s parent, its parent and so on, from ``table``."""
    found: set[int] = set()
    parent = table.get(pid, (0, ""))[0]
    while parent and parent not in found and parent in table:
        found.add(parent)
        parent = table[parent][0]
    return found


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _SNAP_PROCESS = 0x00000002
    _SNAP_MODULES = 0x00000008 | 0x00000010
    _ERROR_BAD_LENGTH = 24
    _SNAPSHOT_ATTEMPTS = 3
    _MAX_PATH = 260
    _MAX_MODULE_NAME = 256
    _NO_HANDLE = wintypes.HANDLE(-1).value

    class _ProcessEntry(ctypes.Structure):
        """The ``PROCESSENTRY32W`` record ``Process32NextW`` fills."""

        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * _MAX_PATH),
        ]

    class _ModuleEntry(ctypes.Structure):
        """The ``MODULEENTRY32W`` record ``Module32NextW`` fills."""

        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("th32ModuleID", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("GlblcntUsage", wintypes.DWORD),
            ("ProccntUsage", wintypes.DWORD),
            ("modBaseAddr", ctypes.c_void_p),
            ("modBaseSize", wintypes.DWORD),
            ("hModule", wintypes.HMODULE),
            ("szModule", wintypes.WCHAR * _MAX_MODULE_NAME),
            ("szExePath", wintypes.WCHAR * _MAX_PATH),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    _kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _PROCESS_ARGS = (wintypes.HANDLE, ctypes.POINTER(_ProcessEntry))
    _MODULE_ARGS = (wintypes.HANDLE, ctypes.POINTER(_ModuleEntry))
    _kernel32.Process32FirstW.argtypes = _PROCESS_ARGS
    _kernel32.Process32NextW.argtypes = _PROCESS_ARGS
    _kernel32.Module32FirstW.argtypes = _MODULE_ARGS
    _kernel32.Module32NextW.argtypes = _MODULE_ARGS
    _kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    _kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    )
    _QUERY_LIMITED_INFORMATION = 0x1000
    _IMAGE_PATH_CHARS = 32768

    def _image_path(pid: int) -> str:
        """Return the image ``QueryFullProcessImageNameW`` names for ``pid``, or ''."""
        handle = _kernel32.OpenProcess(_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            size = wintypes.DWORD(_IMAGE_PATH_CHARS)
            buffer = ctypes.create_unicode_buffer(_IMAGE_PATH_CHARS)
            named = _kernel32.QueryFullProcessImageNameW(
                handle, 0, buffer, ctypes.byref(size)
            )
            return buffer.value if named else ""
        finally:
            _kernel32.CloseHandle(handle)

    def _snapshot(flags: int, pid: int) -> int | None:
        """Return a ``CreateToolhelp32Snapshot`` handle for ``pid``, or None."""
        for _attempt in range(_SNAPSHOT_ATTEMPTS):
            handle = _kernel32.CreateToolhelp32Snapshot(flags, pid)
            if handle not in (None, _NO_HANDLE):
                return int(handle)
            if ctypes.get_last_error() != _ERROR_BAD_LENGTH:
                return None
        return None

    def _process_table() -> dict[int, tuple[int, str]]:
        """Return each running process id with its parent's id and its image name.

        Raises ``OSError`` when ``_snapshot`` gets no process list.
        """
        handle = _snapshot(_SNAP_PROCESS, 0)
        if handle is None:
            raise ctypes.WinError(ctypes.get_last_error())
        table: dict[int, tuple[int, str]] = {}
        entry = _ProcessEntry()
        entry.dwSize = ctypes.sizeof(_ProcessEntry)
        try:
            more = _kernel32.Process32FirstW(handle, ctypes.byref(entry))
            while more:
                table[entry.th32ProcessID] = (
                    entry.th32ParentProcessID,
                    entry.szExeFile,
                )
                more = _kernel32.Process32NextW(handle, ctypes.byref(entry))
        finally:
            _kernel32.CloseHandle(handle)
        return table

    def _module_files(pid: int) -> list[str] | None:
        """Return the file of each module ``pid`` has loaded, or None on refusal."""
        handle = _snapshot(_SNAP_MODULES, pid)
        if handle is None:
            return None
        files: list[str] = []
        entry = _ModuleEntry()
        entry.dwSize = ctypes.sizeof(_ModuleEntry)
        try:
            more = _kernel32.Module32FirstW(handle, ctypes.byref(entry))
            while more:
                files.append(entry.szExePath)
                more = _kernel32.Module32NextW(handle, ctypes.byref(entry))
        finally:
            _kernel32.CloseHandle(handle)
        return files

    def _windows_processes() -> list[InstallProcess]:
        """Return each other process with a module or its image under ``sys.prefix``.

        An ancestor of this process counts only for files in ``install_folders``.
        """
        prefix, written = install_folders()
        whole = (_folded(prefix),)
        writable = tuple(_folded(folder) for folder in written)
        table = _process_table()
        own = os.getpid()
        elders = _ancestors(table, own)
        found: list[InstallProcess] = []
        for pid, (_parent, image) in sorted(table.items()):
            if pid in (0, own):
                continue
            files = _module_files(pid)
            if files is None:
                image_file = _image_path(pid)
                if pid not in elders and image_file and _inside(image_file, whole):
                    found.append(InstallProcess(pid=pid, image=image, files=()))
                continue
            scope = writable if pid in elders else whole
            mapped = tuple(path for path in files if _inside(path, scope))
            if mapped:
                found.append(InstallProcess(pid=pid, image=image, files=mapped))
        return found


def install_processes() -> list[InstallProcess]:
    """Return ``_windows_processes`` on Windows, and no process elsewhere."""
    if sys.platform == "win32":
        return _windows_processes()
    return []


def _pip_install_argv() -> list[str]:
    """Return the quiet ``pip install`` argv of ``sys.executable``.

    From Python 3.12 the argv carries ``--break-system-packages``.
    """
    argv = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--quiet",
        "--disable-pip-version-check",
    ]
    if sys.version_info >= (3, 12):
        argv.append("--break-system-packages")
    return argv


def _discard(path: str) -> bool:
    """Remove the file at ``path`` and return True.

    When ``os.remove`` raises, print a note and return False.
    """
    try:
        os.remove(path)
    except OSError as exc:
        print(f"  NOTE: {path} not removed: {exc}")
        return False
    return True


def planned_changes(required: list[str], upgrade: bool) -> list[Change] | None:
    """Return each ``Change`` the ``--dry-run`` report of a ``required`` install names.

    ``upgrade`` adds ``--upgrade``, and a pip run that writes no report returns None.
    """
    from tools.deps import installed_version

    handle, report = tempfile.mkstemp(prefix="acervator-install-plan-", suffix=".json")
    os.close(handle)
    argv = [*_pip_install_argv(), "--dry-run", "--report", report]
    if upgrade:
        argv.append("--upgrade")
    try:
        result = subprocess.run(
            [*argv, *required],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            said = (result.stderr or result.stdout or "").strip().splitlines()
            last = said[-1] if said else "no output"
            print(f"  pip exited {result.returncode}: {last}")
            return None
        with open(report, encoding="utf-8") as stream:
            plan = json.load(stream)
    finally:
        _discard(report)
    changes = []
    for entry in plan.get("install", []):
        metadata = entry.get("metadata", {})
        name = str(metadata.get("name", ""))
        changes.append(
            Change(
                name=name,
                version=str(metadata.get("version", "")),
                installed=installed_version(name),
            )
        )
    return changes


def _package_files(name: str) -> set[str]:
    """Return each file the RECORD of the installed ``name`` lists, ``_folded``."""
    try:
        found = distribution(name)
    except PackageNotFoundError:
        return set()
    return {_folded(str(found.locate_file(path))) for path in found.files or ()}


def _holding(name: str, processes: list[InstallProcess]) -> list[InstallProcess]:
    """Return the ``processes`` that map a file of ``name``, or list no ``files``."""
    files = _package_files(name)
    return [
        process
        for process in processes
        if not process.files
        or files.intersection(_folded(path) for path in process.files)
    ]


def _describe(change: Change) -> str:
    """Return ``change`` as one line naming its ``version`` and ``installed``."""
    if change.installed is None:
        return f"{change.name} {change.version}, not installed now"
    return f"{change.name} {change.installed} -> {change.version}"


def _print_processes(processes: list[InstallProcess]) -> None:
    """Print each of ``processes`` with its ``pid``, ``image`` and first file."""
    for process in processes:
        if not process.files:
            print(f"    pid {process.pid} {process.image}: its files were not listed")
            continue
        more = len(process.files) - 1
        tail = f", and {more} more" if more else ""
        print(f"    pid {process.pid} {process.image} holds {process.files[0]}{tail}")


def apply_changes(changes: list[Change]) -> bool:
    """Install ``changes`` at each ``version`` with ``--no-deps``; True on exit 0."""
    pins = [f"{change.name}=={change.version}" for change in changes]
    result = subprocess.run([*_pip_install_argv(), "--no-deps", *pins], check=False)
    return result.returncode == 0


def _upgrade_split(
    required: list[str], needed: list[Change], others: list[InstallProcess]
) -> tuple[list[Change], list[Change]]:
    """Return the changes to install and the upgrades that wait, for ``required``.

    An upgrade waits while ``others`` holds a process; with no upgrade plan, ``needed``.
    """
    planned = planned_changes(required, upgrade=True)
    if planned is None:
        print("  NOTE: newer releases could not be read; the installed versions stand.")
        return needed, []
    if not planned:
        print("  Every requirement is installed and current.")
    if not others:
        return planned, []
    named = {change.name.lower() for change in needed}
    return needed, [change for change in planned if change.name.lower() not in named]


def install_requirements(required: list[str], upgrade: bool) -> bool:
    """Install what ``required`` lacks; refuse to change a package a process holds.

    With ``upgrade``, ``_upgrade_split`` adds newer releases while no process runs.
    """
    try:
        others = install_processes()
    except OSError as exc:
        print(f"  The running programs could not be listed: {exc}")
        others = [InstallProcess(pid=0, image="unlisted", files=())]
    needed = planned_changes(required, upgrade=False)
    if needed is None:
        print("\n  ERROR: pip could not plan the install. Nothing was changed.")
        return False
    holders = {
        change: _holding(change.name, others)
        for change in needed
        if change.installed is not None
    }
    blocked = {change: found for change, found in holders.items() if found}
    if blocked:
        print("\n  REFUSED: these must change, and another program holds them:")
        for change, found in blocked.items():
            print(f"    {_describe(change)}")
            _print_processes(found)
        print("  Close those programs, then build again. Nothing was changed.")
        return False
    writes, waiting = (
        _upgrade_split(required, needed, others) if upgrade else (needed, [])
    )
    for change in writes:
        print(f"  Installing {_describe(change)}")
    if waiting:
        print("\n  Another Python program runs from this install:")
        _print_processes(others)
        print("  These upgrades wait until no other Python program runs:")
        for change in waiting:
            print(f"    {_describe(change)}")
    if not writes:
        if not waiting and not upgrade:
            print("  Every requirement is installed.")
        return True
    if not apply_changes(writes):
        print("\n  ERROR: pip did not finish the install.")
        return False
    print("  The install finished.")
    return True


def check_and_install_deps(upgrade: bool = False) -> bool:
    """Hand the ``CONSUMER`` requirements and ``upgrade`` to ``install_requirements``.

    ``tools.deps`` raises when pyproject.toml states no requirement, and this refuses.
    """
    from tools.deps import (
        CONSUMER_EXTRAS,
        DependencySourceError,
        requirements_for,
    )

    try:
        required = requirements_for(CONSUMER_EXTRAS[CONSUMER])
    except DependencySourceError as exc:
        print(f"\n  ERROR: {exc}")
        print("  pyproject.toml is the only dependency source. Restore it.")
        return False

    print(
        f"  Source: pyproject.toml, {len(required)} requirements "
        f"for the {CONSUMER} install"
    )
    return install_requirements(required, upgrade)


def is_macos() -> bool:
    """Report whether ``sys.platform`` is darwin."""
    return sys.platform == "darwin"


def is_windows() -> bool:
    """Report whether ``sys.platform`` starts with win."""
    return sys.platform.startswith("win")


def builder_name() -> str:
    """Return ``MACOS_BUILDER`` or ``WINDOWS_BUILDER`` for this platform, else ''."""
    if is_macos():
        return MACOS_BUILDER
    if is_windows():
        return WINDOWS_BUILDER
    return ""


def powershell_exe() -> str:
    """Return the absolute PowerShell path ``shutil.which`` resolves, or ''."""
    return shutil.which("powershell") or ""


def bash_exe() -> str:
    """Return the absolute bash path ``shutil.which`` resolves, or ''."""
    return shutil.which("bash") or ""


def build_argv(script: str, variants: tuple[str, ...]) -> list[str]:
    """Return the argv running ``script`` for ``variants``, or [] with no interpreter.

    ``MACOS_BUILDER`` takes one ``--variant`` per name and ``--dmg``;
    ``WINDOWS_BUILDER`` takes the names comma-joined behind one ``-Variant``.
    """
    if is_macos():
        bash = bash_exe()
        if not bash:
            return []
        argv = [bash, script, "--dmg"]
        for variant in variants:
            argv += ["--variant", variant]
        return argv
    powershell = powershell_exe()
    if not powershell:
        return []
    return [
        powershell,
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        script,
        "-Variant",
        ",".join(variants),
    ]


def application_path(root: str, entry: str) -> str:
    """Return where a build folder named ``entry`` under ``root`` holds its application.

    A name that cannot hold one for this platform answers ''.
    """
    if is_macos():
        if not entry.endswith(APP_SUFFIX):
            return ""
        return os.path.join(root, entry)
    return os.path.join(root, entry, f"{entry}.exe")


def dist_dir() -> str:
    """Return the absolute ``DIST_DIRNAME`` path under ``PROJECT_ROOT``."""
    return os.path.join(PROJECT_ROOT, DIST_DIRNAME)


def build_folder_names(root: str = "") -> set[str]:
    """Return the names of the folders under ``root``, ``dist_dir`` when empty, now."""
    root = root or dist_dir()
    if not os.path.isdir(root):
        return set()
    return {
        name for name in os.listdir(root) if os.path.isdir(os.path.join(root, name))
    }


def build_outputs(skip: frozenset[str] = frozenset()) -> list[str]:
    """Return the ``application_path`` results under ``dist_dir`` outside ``skip``.

    Each build claims a folder of its own, so passing the ``build_folder_names``
    taken before a run leaves only what that run produced, newest first.
    """
    root = dist_dir()
    if not os.path.isdir(root):
        return []
    found = []
    for name in os.listdir(root):
        if name in skip:
            continue
        application = application_path(root, name)
        if application and os.path.exists(application):
            found.append(application)
    found.sort(key=os.path.getmtime, reverse=True)
    return found


def disk_image_names() -> set[str]:
    """Return the .dmg names present directly under ``dist_dir`` right now."""
    root = dist_dir()
    if not os.path.isdir(root):
        return set()
    return {name for name in os.listdir(root) if name.endswith(".dmg")}


def disk_images(skip: frozenset[str] = frozenset()) -> list[str]:
    """Return the .dmg paths under ``dist_dir`` whose name is outside ``skip``."""
    root = dist_dir()
    if not os.path.isdir(root):
        return []
    return sorted(
        os.path.join(root, name)
        for name in os.listdir(root)
        if name.endswith(".dmg") and name not in skip
    )


def stamp_builder_dates(
    finished_at: float, names: tuple[str, ...] = BUILDER_NAMES
) -> list[str]:
    """Set each ``names`` mtime under ``PROJECT_ROOT`` to ``finished_at``.

    ``names`` defaults to ``BUILDER_NAMES``; ``launch_macos`` passes
    ``MAC_BUILDER_NAMES`` so a Mac build never moves a Windows builder's date.
    """
    stamped = []
    for name in names:
        path = os.path.join(PROJECT_ROOT, name)
        if not os.path.exists(path):
            print(f"  NOTE: {name} is not under {PROJECT_ROOT}; its date is unchanged.")
            continue
        try:
            # os.utime rewrites the two times only, so the tracked bytes never move.
            os.utime(path, (finished_at, finished_at))
        except OSError as exc:
            print(f"  NOTE: {name} date not set: {exc}")
            continue
        stamped.append(name)
    return stamped


def write_smartscreen_help(folder: str) -> None:
    """Write the "if Windows blocks this" note beside a built executable."""
    help_path = os.path.join(folder, SMARTSCREEN_HELP_NAME)
    try:
        with open(help_path, "w", encoding="utf-8") as handle:
            handle.write(SMARTSCREEN_HELP)
        print(f"  Help file: {help_path}")
    except OSError as exc:
        print(f"  NOTE: help file not written: {exc}")


def add_defender_exclusion(powershell: str) -> None:
    """Ask Windows Defender to exclude the whole ``dist_dir``, which builds add to.

    ``RunAs`` raises an administrator prompt, so the wait is capped at
    ``DEFENDER_PROMPT_SECONDS`` and an unanswered prompt reports as skipped.
    """
    root = dist_dir()
    if not os.path.isdir(root):
        return
    print("\n  Adding Windows Defender exclusion...")
    quoted = f'"{root}"'
    inner = (
        f'Start-Process "{powershell}" -Verb RunAs -Wait '
        f"-ArgumentList '-Command Add-MpPreference "
        f"-ExclusionPath {quoted}'"
    )
    try:
        exclusion = subprocess.run(
            [powershell, "-Command", inner],
            capture_output=True,
            check=False,
            timeout=DEFENDER_PROMPT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        print(
            f"  Defender exclusion skipped (no answer in "
            f"{DEFENDER_PROMPT_SECONDS}s)."
        )
        return
    if exclusion.returncode == 0:
        print("  Defender exclusion added.")
    else:
        print("  Defender exclusion skipped (admin prompt declined).")


def run_build(variants: tuple[str, ...]) -> bool:
    """Execute this platform's ``builder_name`` script for ``variants``."""
    script_name = builder_name()
    if not script_name:
        print(f"\n  ERROR: no build script is known for platform {sys.platform!r}.")
        print(f"  {WINDOWS_BUILDER} builds on Windows and {MACOS_BUILDER} on macOS.")
        return False

    script_path = os.path.join(PROJECT_ROOT, script_name)
    if not os.path.exists(script_path):
        print(f"\n  ERROR: {script_name} not found at:\n  {script_path}")
        print(f"  Make sure the build entry point and {script_name} are")
        print("  in the same folder.")
        return False

    argv = build_argv(script_path, variants)
    if not argv:
        interpreter = "bash" if is_macos() else "powershell"
        print(f"\n  ERROR: {interpreter} not found on PATH.")
        print(f"  This build runs {script_name} and needs it.")
        return False

    print(f"\n  Script: {script_path}")
    print(f"  Variants: {', '.join(variants)}")
    print("  Starting build...\n")
    print("=" * 60)

    result = subprocess.run(argv, cwd=PROJECT_ROOT, check=False)
    print("=" * 60)

    if is_windows():
        add_defender_exclusion(argv[0])

    return result.returncode == 0


def unresolved_libraries(log: Iterable[str]) -> list[str]:
    """Return each ``log`` line that carries one of the ``UNRESOLVED_LIBRARY_MARKS``."""
    return [
        line.rstrip()
        for line in log
        if any(mark in line for mark in UNRESOLVED_LIBRARY_MARKS)
    ]


def set_aside(root: str, name: str) -> str:
    """Add ``REFUSED_SUFFIX`` to folder ``name`` under ``root``; return its path or ''.

    ``os.rename`` gets ``RENAME_ATTEMPTS`` tries, ``RENAME_WAIT_SECONDS`` apart.
    """
    source = os.path.join(root, name)
    target = os.path.join(root, f"{name}{REFUSED_SUFFIX}")
    ordinal = 2
    while os.path.exists(target):
        target = os.path.join(root, f"{name}{REFUSED_SUFFIX}-{ordinal}")
        ordinal += 1
    for attempt in range(1, RENAME_ATTEMPTS + 1):
        try:
            os.rename(source, target)
        except OSError as exc:
            print(f"  NOTE: try {attempt} of {RENAME_ATTEMPTS} to rename failed: {exc}")
            if attempt < RENAME_ATTEMPTS:
                time.sleep(RENAME_WAIT_SECONDS)
            continue
        return target
    return ""


def work_folder(spec: str) -> str:
    """Return the folder PyInstaller works in when ``pack`` runs it on ``spec``.

    That is ``WORK_DIRNAME`` and the stem of ``spec``, in the folder ``spec`` sits in.
    """
    folder = os.path.dirname(os.path.abspath(spec))
    stem = os.path.splitext(os.path.basename(spec))[0]
    return os.path.join(folder, WORK_DIRNAME, stem)


def _built_name_pattern() -> re.Pattern[str]:
    """Return the pattern of each program and package file name a Windows build writes.

    Group ``version`` holds the ``sanitise`` form of a version ``utc_moment`` dates.
    """
    unresolved = re.escape(UNRESOLVED_LOCAL)
    dirty = re.escape(DIRTY_SUFFIX)
    moment = re.sub(r"\d", r"\\d", re.escape(utc_moment("0")))
    stamped = rf"{moment}\.g[0-9a-f]{{{COMMIT_DIGITS}}}"
    version = rf"\d+(?:\.\d+)*-(?:{stamped}|{unresolved})(?:{dirty})?"
    variant = "|".join(re.escape(name) for name in VARIANTS)
    suffix = "|".join(re.escape(end) for end in (PROGRAM_SUFFIX, PACKAGE_SUFFIX))
    return re.compile(
        rf"{re.escape(APP_NAME)}-(?P<version>{version})-(?:{variant})"
        rf"(?:-[2-9]|-[1-9]\d+)?(?:{suffix})"
    )


BUILT_FILE_NAME = _built_name_pattern()


def _is_link(info: os.stat_result) -> bool:
    """Report whether ``info`` carries ``REPARSE_NAME_SURROGATE``, as a link does."""
    return bool(getattr(info, "st_reparse_tag", 0) & REPARSE_NAME_SURROGATE)


def is_plain_folder(path: str) -> bool:
    """Report whether ``os.lstat`` reads ``path`` as a folder and not a link."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode) and not _is_link(info)


def earlier_build_files(work: str, version: str) -> list[tuple[str, int]]:
    """Return each ``BUILT_FILE_NAME`` in ``work`` not of ``version``, with its size.

    Each is a regular file directly in ``work``, with one name and no ``_is_link`` tag.
    """
    try:
        names = sorted(os.listdir(work))
    except OSError:
        return []
    found: list[tuple[str, int]] = []
    for name in names:
        built = BUILT_FILE_NAME.fullmatch(name)
        if built is None or built["version"] == version:
            continue
        path = os.path.join(work, name)
        try:
            info = os.lstat(path)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not _is_link(info):
            found.append((path, info.st_size))
    return found


def remove_earlier_builds(work: str, version: str) -> list[str]:
    """Remove the ``earlier_build_files`` of ``work``; print one line naming them.

    Nothing goes unless ``work`` and its parent both read as ``is_plain_folder``.
    """
    if not (is_plain_folder(os.path.dirname(work)) and is_plain_folder(work)):
        if os.path.lexists(work):
            print(f"  NOTE: {work} or its parent is not a plain folder; none removed.")
        return []
    removed: list[str] = []
    total = 0
    for path, size in earlier_build_files(work, version):
        if _discard(path):
            removed.append(os.path.basename(path))
            total += size
    if removed:
        noun = "file" if len(removed) == 1 else "files"
        print(
            f"  Removed {len(removed)} earlier build {noun}, {total:,} bytes, "
            f"from {work}: {', '.join(removed)}"
        )
    return removed


def pack(spec: str) -> int:
    """Run PyInstaller on ``spec`` after ``remove_earlier_builds``, and print its log.

    Return 1 on ``unresolved_libraries``; each folder the run adds under the
    ``DIST_DIRNAME`` of ``spec`` gets ``set_aside``.
    """
    folder = os.path.dirname(os.path.abspath(spec))
    root = os.path.join(folder, DIST_DIRNAME)
    remove_earlier_builds(work_folder(spec), sanitise(read_acervator_version(folder)))
    before = build_folder_names(root)
    argv = [sys.executable, "-m", "PyInstaller", os.path.abspath(spec), "--noconfirm"]
    log: list[str] = []
    with subprocess.Popen(
        argv,
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    ) as packer:
        for line in packer.stdout or ():
            print(line, end="", flush=True)
            log.append(line)
    if packer.returncode != 0:
        return packer.returncode
    unresolved = unresolved_libraries(log)
    if not unresolved:
        return 0
    print(
        f"\n  REFUSED: the packing log names {len(unresolved)} line(s) "
        "for a library PyInstaller could not resolve:"
    )
    for line in unresolved:
        print(f"    {line}")
    print("  A library in this install is not whole, so this build is not finished.")
    for name in sorted(build_folder_names(root) - before):
        moved = set_aside(root, name)
        if moved:
            print(f"  {os.path.join(root, name)} is now {moved}")
    return 1


def launch(variants: tuple[str, ...]) -> bool:
    """Build ``variants`` and report the executables the run produced.

    Returns True when ``run_build`` succeeded and left at least one new folder
    under ``dist_dir``.
    """
    try:
        os.chdir(PROJECT_ROOT)
    except OSError as exc:
        print(f"  NOTE: could not change directory to {PROJECT_ROOT}: {exc}")

    print(HEADER)
    print(f"  Surface: {', '.join(variants)}")

    print("\n[1/3] Checking Python...")
    if not check_python():
        return False

    print("\n[2/3] Checking dependencies...")
    if not check_pip():
        return False
    if not check_and_install_deps():
        return False

    print("\n[3/3] Building application...")
    before = build_folder_names()
    images_before = disk_image_names()
    if not run_build(variants):
        print("\n  Build failed. Check the output above for errors.")
        return False

    built = build_outputs(skip=frozenset(before))
    if not built:
        print(f"\n  Build reported success but added no folder under {dist_dir()}.")
        return False

    stamped = stamp_builder_dates(time.time())
    if stamped:
        print(f"\n  Build date set on: {', '.join(stamped)}")

    for application in built:
        print(f"\n  Build complete: {application}")
        if is_windows():
            write_smartscreen_help(os.path.dirname(application))
    if is_macos():
        for image in disk_images(skip=frozenset(images_before)):
            print(f"  Disk image: {image}")
        print(GATEKEEPER_NOTICE)
    else:
        print(SMARTSCREEN_NOTICE)
    return True


def gh_exe() -> str:
    """Return the absolute gh path ``shutil.which`` resolves, or ''."""
    return shutil.which(GH_EXE_NAME) or ""


def gh_output(
    argv: list[str], timeout: int = GH_CALL_SECONDS
) -> subprocess.CompletedProcess:
    """Run gh with ``argv`` from ``PROJECT_ROOT`` and capture what it printed."""
    return subprocess.run(
        [gh_exe(), *argv],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


def gh_said(result: subprocess.CompletedProcess) -> str:
    """Return the text ``result`` carries on either stream, stripped."""
    return (result.stderr or result.stdout or "").strip()


def github_reach() -> tuple[int, str]:
    """Return the exit code and text ``GH_REACH_ENDPOINT`` answered gh with.

    A timeout answers 1 so the caller reads it as GitHub not answering.
    """
    try:
        result = gh_output(["api", GH_REACH_ENDPOINT])
    except subprocess.TimeoutExpired:
        return 1, f"gh api did not answer within {GH_CALL_SECONDS} seconds"
    return result.returncode, gh_said(result)


def git_said(*args: str) -> str:
    """Return git's stripped stdout in ``PROJECT_ROOT``, or '' on any failure."""
    git = shutil.which("git")
    if not git:
        return ""
    result = subprocess.run(
        [git, *args],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=GH_CALL_SECONDS,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def current_branch() -> str:
    """Return the branch ``git_said`` names for ``PROJECT_ROOT``, or ''."""
    named = git_said("rev-parse", "--abbrev-ref", "HEAD")
    return "" if named == "HEAD" else named


def head_commit() -> str:
    """Return the full commit id ``git_said`` names for HEAD, or ''."""
    return git_said("rev-parse", "HEAD")


def macos_runs(ref: str) -> list[dict]:
    """Return the ``MACOS_WORKFLOW`` runs gh lists for ``ref``, newest first."""
    result = gh_output(
        [
            "run",
            "list",
            "--workflow",
            MACOS_WORKFLOW,
            "--branch",
            ref,
            "--limit",
            RUN_LIST_LIMIT,
            "--json",
            "databaseId,status,conclusion,url,headSha",
        ]
    )
    if result.returncode != 0:
        raise MacBuildError(gh_said(result))
    return json.loads(result.stdout or "[]")


def live_macos_run(ref: str, commit: str) -> dict | None:
    """Return the live ``macos_runs`` entry on ``ref`` whose head is ``commit``.

    A run in ``LIVE_RUN_STATES`` building any other commit is not returned, so
    joining it cannot hand back a bundle naming a tree the caller is not on.
    """
    for run in macos_runs(ref):
        if run.get("status") not in LIVE_RUN_STATES:
            continue
        if commit and run.get("headSha") != commit:
            continue
        return run
    return None


def start_macos_run(ref: str) -> dict:
    """Start ``MACOS_WORKFLOW`` on ``ref`` and return the run gh then lists for it."""
    known = {run["databaseId"] for run in macos_runs(ref)}
    started = gh_output(["workflow", "run", MACOS_WORKFLOW, "--ref", ref])
    if started.returncode != 0:
        raise MacBuildError(gh_said(started))
    deadline = time.monotonic() + RUN_APPEARS_SECONDS
    while time.monotonic() < deadline:
        for run in macos_runs(ref):
            if run["databaseId"] not in known:
                return run
        time.sleep(RUN_POLL_SECONDS)
    raise MacBuildError(
        f"the run started on {ref} but gh listed no new run "
        f"within {RUN_APPEARS_SECONDS} seconds"
    )


def wait_for_run(run_id: int) -> str:
    """Print the elapsed time and status until ``run_id`` ends, returning its conclusion.

    Raises ``MacBuildError`` once the wait passes ``RUN_CEILING_SECONDS``.
    """
    started = time.monotonic()
    while True:
        elapsed = int(time.monotonic() - started)
        if elapsed > RUN_CEILING_SECONDS:
            raise MacBuildError(
                f"run {run_id} was still going after {RUN_CEILING_SECONDS} seconds"
            )
        result = gh_output(["run", "view", str(run_id), "--json", "status,conclusion"])
        if result.returncode != 0:
            raise MacBuildError(gh_said(result))
        seen = json.loads(result.stdout or "{}")
        status = str(seen.get("status") or "unknown")
        minutes, seconds = divmod(elapsed, SECONDS_PER_MINUTE)
        print(f"  [{minutes:02d}:{seconds:02d}] the Mac build is {status}", flush=True)
        if status not in LIVE_RUN_STATES:
            return str(seen.get("conclusion") or status)
        time.sleep(RUN_POLL_SECONDS)


def bundle_bytes(path: str) -> int:
    """Return the size of ``path``, summing every file under it when it is a folder."""
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for folder, _subfolders, files in os.walk(path):
        for name in files:
            found = os.path.join(folder, name)
            if os.path.isfile(found) and not os.path.islink(found):
                total += os.path.getsize(found)
    return total


def free_dist_path(name: str) -> str:
    """Return a ``dist_dir`` path for ``name``, adding -2 before its suffix when taken.

    Only ``APP_SUFFIX`` and ``DMG_SUFFIX`` count as the suffix, so the dots in a
    version keep their place, and nothing under ``dist_dir`` is replaced.
    """
    stem, suffix = name, ""
    for known in (APP_SUFFIX, DMG_SUFFIX):
        if name.endswith(known):
            stem, suffix = name[: -len(known)], known
            break
    candidate = os.path.join(dist_dir(), name)
    ordinal = 2
    while os.path.exists(candidate):
        candidate = os.path.join(dist_dir(), f"{stem}-{ordinal}{suffix}")
        ordinal += 1
    return candidate


def collect_run_artifact(run_id: int, variant: str) -> list[str]:
    """Move ``variant``'s ``APP_SUFFIX`` and ``DMG_SUFFIX`` items from ``run_id`` into dist.

    The whole ``MACOS_ARTIFACT`` downloads to a temporary folder first, so only
    the named ``variant`` reaches ``dist_dir``.
    """
    os.makedirs(dist_dir(), exist_ok=True)
    staging = tempfile.mkdtemp(prefix="acervator-macos-")
    try:
        got = gh_output(
            [
                "run",
                "download",
                str(run_id),
                "--name",
                MACOS_ARTIFACT,
                "--dir",
                staging,
            ],
            timeout=DOWNLOAD_SECONDS,
        )
        if got.returncode != 0:
            raise MacBuildError(gh_said(got))
        wanted = (f"-{variant}{APP_SUFFIX}", f"-{variant}{DMG_SUFFIX}")
        landed = []
        for name in sorted(os.listdir(staging)):
            if not name.endswith(wanted):
                continue
            destination = free_dist_path(name)
            shutil.move(os.path.join(staging, name), destination)
            landed.append(destination)
        if not landed:
            raise MacBuildError(
                f"run {run_id} carried no {variant} application or disk image"
            )
        return landed
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def launch_macos(variants: tuple[str, ...]) -> bool:
    """Build ``variants`` on the macOS runner and land each one's items in ``dist``.

    Returns False with ``NOT_SIGNED_IN_NOTICE`` or ``NO_ANSWER_NOTICE`` when gh
    cannot reach GitHub, and False with the reason when a step raises
    ``MacBuildError``.
    """
    try:
        os.chdir(PROJECT_ROOT)
    except OSError as exc:
        print(f"  NOTE: could not change directory to {PROJECT_ROOT}: {exc}")

    print(HEADER)
    print(f"  Surface: {', '.join(variants)}   Platform: macOS")

    print("\n[1/4] Checking GitHub...")
    if not gh_exe():
        print(f"\n  ERROR: {GH_EXE_NAME} not found on PATH.")
        print("  The Mac build runs on GitHub and needs the GitHub CLI.")
        print("  Install it from https://cli.github.com/")
        return False
    code, said = github_reach()
    if code == GH_NOT_SIGNED_IN_EXIT:
        print(NOT_SIGNED_IN_NOTICE)
        print(f"  gh said: {said}")
        return False
    if code != 0:
        print(NO_ANSWER_NOTICE)
        print(f"  gh said: {said}")
        return False
    print(f"  Signed in, and GitHub answered {GH_REACH_ENDPOINT}.")

    ref = current_branch()
    if not ref:
        print("\n  ERROR: this copy is on no named branch, so there is no")
        print("  branch for GitHub to build. Check out a branch and retry.")
        return False
    print(f"  Branch: {ref}")

    here = head_commit()
    print(f"  Your copy is on commit: {here[:COMMIT_DIGITS] or 'unreadable'}")

    try:
        print("\n[2/4] Starting the Mac build...")
        run = live_macos_run(ref, here)
        if run is None:
            run = start_macos_run(ref)
            print(f"  Started run {run['databaseId']}")
        else:
            print(f"  Joined run {run['databaseId']}, already building")
        print(f"  Watch it at: {run['url']}")
        built = str(run.get("headSha") or "")
        print(f"  GitHub is building commit: {built[:COMMIT_DIGITS] or 'unreported'}")
        if here and built and here != built:
            print(COMMIT_GAP_NOTICE)

        print("\n[3/4] Waiting. A Mac build takes about 13 minutes.")
        conclusion = wait_for_run(run["databaseId"])
        if conclusion != "success":
            print(f"\n  The Mac build ended as: {conclusion}")
            print(f"  Read what failed at: {run['url']}")
            return False

        print(f"\n[4/4] Bringing run {run['databaseId']} into {dist_dir()}...")
        landed = []
        for variant in variants:
            landed += collect_run_artifact(run["databaseId"], variant)
    except (MacBuildError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        print(f"\n  ERROR: {exc}")
        return False

    stamped = stamp_builder_dates(time.time(), MAC_BUILDER_NAMES)
    if stamped:
        print(f"\n  Build date set on: {', '.join(stamped)}")
    for path in landed:
        print(f"\n  Build complete: {path}")
        print(f"  Size: {bundle_bytes(path):,} bytes")
    print(f"\n  From run {run['databaseId']}: {run['url']}")
    print(DISK_IMAGE_NOTICE)
    print(GATEKEEPER_NOTICE)
    return True


def main(argv: list[str] | None = None) -> int:
    """Run the ``install`` or ``pack`` command ``argv`` names; return its exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.build_launcher",
        description="The install and packing steps build_windows.ps1 runs.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="install what the build lacks")
    install.add_argument(
        "--upgrade",
        action="store_true",
        help="also install newer releases while no other Python program runs",
    )
    packing = commands.add_parser("pack", help="pack one spec file with PyInstaller")
    packing.add_argument("spec", help="the spec file to pack")
    args = parser.parse_args(argv)
    if args.command == "install":
        if not check_pip():
            return 1
        return 0 if check_and_install_deps(upgrade=args.upgrade) else 1
    return pack(args.spec)


__all__ = [
    "APP_SUFFIX",
    "BUILDER_NAMES",
    "BUILT_FILE_NAME",
    "COMMIT_GAP_NOTICE",
    "CONSUMER",
    "DEFENDER_PROMPT_SECONDS",
    "DISK_IMAGE_NOTICE",
    "DMG_SUFFIX",
    "GATEKEEPER_NOTICE",
    "GH_NOT_SIGNED_IN_EXIT",
    "GH_REACH_ENDPOINT",
    "HEADER",
    "LIVE_RUN_STATES",
    "MACOS_ARTIFACT",
    "MACOS_BUILDER",
    "MACOS_WORKFLOW",
    "MAC_BUILDER_NAMES",
    "NOT_SIGNED_IN_NOTICE",
    "NO_ANSWER_NOTICE",
    "PACKAGE_SUFFIX",
    "PROGRAM_SUFFIX",
    "PROJECT_ROOT",
    "REFUSED_SUFFIX",
    "REPARSE_NAME_SURROGATE",
    "SMARTSCREEN_HELP",
    "SMARTSCREEN_NOTICE",
    "UNRESOLVED_LIBRARY_MARKS",
    "WINDOWS_BUILDER",
    "WORK_DIRNAME",
    "Change",
    "InstallProcess",
    "MacBuildError",
    "add_defender_exclusion",
    "application_path",
    "apply_changes",
    "bash_exe",
    "build_argv",
    "build_folder_names",
    "build_outputs",
    "builder_name",
    "bundle_bytes",
    "check_and_install_deps",
    "check_pip",
    "check_python",
    "collect_run_artifact",
    "current_branch",
    "disk_image_names",
    "disk_images",
    "dist_dir",
    "earlier_build_files",
    "free_dist_path",
    "gh_exe",
    "gh_output",
    "gh_said",
    "git_said",
    "github_reach",
    "head_commit",
    "install_folders",
    "install_processes",
    "install_requirements",
    "is_macos",
    "is_plain_folder",
    "is_windows",
    "launch",
    "launch_macos",
    "live_macos_run",
    "macos_runs",
    "main",
    "pack",
    "planned_changes",
    "powershell_exe",
    "remove_earlier_builds",
    "required_python",
    "run_build",
    "set_aside",
    "stamp_builder_dates",
    "start_macos_run",
    "unresolved_libraries",
    "wait_for_run",
    "work_folder",
    "write_smartscreen_help",
]


if __name__ == "__main__":
    sys.exit(main())
