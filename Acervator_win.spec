# -*- mode: python ; coding: utf-8 -*-
"""
Acervator_win.spec — PyInstaller spec for Windows
==========================================================
Produces: dist/Acervator-<version>-<variant>/Acervator-<version>-<variant>.exe

Build command (run on Windows):
    pip install $(python -m tools.deps requirements build)
    pyinstaller Acervator_win.spec

Issue #94 - that first command used to be a hand-copied list of 14
package names written out in this docstring. It was one of eight such
lists and it agreed with none of the others. pyproject.toml is the one
source now, and tools/deps.py reads it. Do not write a package name
back into this file.

Issue #87 - everything this file used to share with Acervator_mac.spec
now lives in tools/spec_common.py: the version reader, the datas
builder, the hidden-import list and the excludes list. What is left
below is per-platform and nothing else. Do not copy a shared value back
into this file; change it in tools/spec_common.py and both platforms
follow.

The resulting .exe is a standalone Windows application.
No NSIS, no separate installer — the dist/ folder IS the application.
Optionally zip one build folder under dist/ for distribution.
"""

import os
import sys

# Project root is where this spec file lives
PROJECT_ROOT = os.path.dirname(os.path.abspath(SPEC))

# PyInstaller EXECS a spec file, it does not import it, so the project
# root is not on sys.path by the time this line runs. Put it there
# before importing the shared module. If the import below fails, the
# build stops here with an ImportError — which is the safe failure. A
# spec that quietly lost half its hidden imports would build clean and
# then fail on the operator's machine at run time.
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from PyInstaller.utils.hooks import collect_submodules  # noqa: E402
from PyInstaller.utils.win32.versioninfo import (  # noqa: E402
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

from tools.build_variants import (  # noqa: E402
    bake_variant_datas,
    requested_variant,
    unique_output_basename,
    windows_file_version_tuple,
    windows_version_fields,
)
from tools.spec_common import (  # noqa: E402
    bake_code_record_datas,
    bake_version_datas,
    build_graceful_datas,
    excludes_for,
    hiddenimports_for,
    read_acervator_version,
    reachable_only,
    report_unreachable,
    runtime_hooks_for,
)

block_cipher = None

RUNTIME_HOOKS = runtime_hooks_for(PROJECT_ROOT)

ACERVATOR_VERSION = read_acervator_version(PROJECT_ROOT)
ACERVATOR_VARIANT = requested_variant()

# The output carries the version and the variant, and steps past a name
# already in dist rather than replacing it. The operator runs builds from
# dist and keeps several side by side; a rebuild must never remove or
# overwrite a bundle a live process may hold open.
OUTPUT_NAME = unique_output_basename(DISTPATH, ACERVATOR_VERSION, ACERVATOR_VARIANT)

ICON_PATH = os.path.join(PROJECT_ROOT, 'resources', 'icon.ico')

# EXE reads `version`; a `version_info` dict is dropped without a warning and
# ships an executable whose Properties pane is blank.
VERSION_NUMBERS = windows_file_version_tuple(ACERVATOR_VERSION)
VERSION_RESOURCE = VSVersionInfo(
    ffi=FixedFileInfo(filevers=VERSION_NUMBERS, prodvers=VERSION_NUMBERS),
    kids=[
        StringFileInfo([
            StringTable(
                '040904B0',
                [
                    StringStruct(name, value)
                    for name, value in windows_version_fields(
                        ACERVATOR_VERSION, ACERVATOR_VARIANT, OUTPUT_NAME
                    ).items()
                ],
            )
        ]),
        VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
    ],
)

# ---------------------------------------------------------------------------
# Collect all source modules.
# collect_submodules('src') stays HERE and not in tools/spec_common.py so
# that the shared module never has to import PyInstaller.
# reachable_only drops the names main.py cannot reach. PyInstaller's own
# import walk still runs, so a dropped name that anything imports stays in,
# unless excludes_for names it: only a screen the window never builds imports it.
# report_unreachable prints every dropped name into the build log first.
# ---------------------------------------------------------------------------
report_unreachable(PROJECT_ROOT)

a = Analysis(
    [os.path.join(PROJECT_ROOT, 'main.py')],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=(
        build_graceful_datas(PROJECT_ROOT, ACERVATOR_VARIANT)
        + bake_version_datas(PROJECT_ROOT)
        + bake_code_record_datas(PROJECT_ROOT)
        + bake_variant_datas(PROJECT_ROOT, ACERVATOR_VARIANT)
    ),
    hiddenimports=(
        reachable_only(collect_submodules('src'), PROJECT_ROOT)
        + hiddenimports_for('windows')
    ),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=RUNTIME_HOOKS,
    excludes=excludes_for(PROJECT_ROOT),
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# ---------------------------------------------------------------------------
# Package into a single directory
# ---------------------------------------------------------------------------
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=OUTPUT_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,                      # Windowed application — no console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    icon=ICON_PATH,
    version=VERSION_RESOURCE,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=OUTPUT_NAME,
)
