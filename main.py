"""
# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.

Acervator entry point: loads settings, starts core services, shows the crypto
MainWindow and runs the Qt event loop.
"""

from __future__ import annotations

# ruff: noqa: SLF001

from typing import Optional, TYPE_CHECKING

# Binds every cached bytecode file inside the program's own code to its source
# hash, which the interpreter rechecks on every import. A cache recording only
# the source's whole-second time cannot separate two writes inside one second.
import importlib.util
import os
import py_compile

PROGRAM_ROOT = os.path.dirname(os.path.abspath(__file__))

#: The package directories the entry point imports its code from. The sweep
#: walks these and never PROGRAM_ROOT itself, so a build folder, a node package
#: tree or a log tree sitting beside the entry point is never walked.
PROGRAM_CODE_DIRS = ("src",)


def _cache_records_its_source(cache_path):
    """Return True when the cache file carries this interpreter's magic and a source hash."""
    try:
        with open(cache_path, "rb") as handle:
            head = handle.read(8)
    except OSError:
        return False
    if len(head) < 8 or head[:4] != importlib.util.MAGIC_NUMBER:
        return False
    return int.from_bytes(head[4:8], "little") & 0b11 == 0b11


def _cache_dirs(root, code_dirs):
    """Yield every ``__pycache__`` directory inside ``code_dirs``, and ``root``'s own."""
    for parent in [os.path.join(root, name) for name in code_dirs]:
        for here, children, _ in os.walk(parent):
            if "__pycache__" in children:
                children.remove("__pycache__")
                yield os.path.join(here, "__pycache__")
    top_level = os.path.join(root, "__pycache__")
    if os.path.isdir(top_level):
        yield top_level


def _sweep_pycache(root, code_dirs):
    """Keep each cached bytecode file under ``code_dirs`` that records its source hash.

    Returns the files kept, rebuilt, deleted and failed and the seconds taken,
    which ``main`` logs once the log manager exists.
    """
    import time as _t

    started = _t.perf_counter()
    kept = 0
    rebuilt = 0
    deleted = 0
    failed = 0
    for cache_dir in _cache_dirs(root, code_dirs):
        try:
            names = os.listdir(cache_dir)
        except OSError:
            failed += 1
            continue
        for cache_path in [
            os.path.join(cache_dir, n) for n in names if n.endswith(".pyc")
        ]:
            try:
                source = importlib.util.source_from_cache(cache_path)
            except (ValueError, NotImplementedError):
                source = ""
            if source and os.path.isfile(source):
                if _cache_records_its_source(cache_path):
                    kept += 1
                    continue
                try:
                    py_compile.compile(
                        source,
                        doraise=False,
                        quiet=2,
                        invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH,
                    )
                except OSError:
                    failed += 1
                else:
                    rebuilt += 1
                    continue
            try:
                os.remove(cache_path)
            except OSError:
                failed += 1
            else:
                deleted += 1
    return kept, rebuilt, deleted, failed, _t.perf_counter() - started


(
    PYCACHE_SWEEP_KEPT,
    PYCACHE_SWEEP_REBUILT,
    PYCACHE_SWEEP_DELETED,
    PYCACHE_SWEEP_FAILED,
    PYCACHE_SWEEP_S,
) = _sweep_pycache(PROGRAM_ROOT, PROGRAM_CODE_DIRS)

# Imported for the QTimer annotation only; PySide6 is imported lazily at run time.
if TYPE_CHECKING:
    from PySide6.QtCore import QTimer


def _early_debug(msg: str, *args: object) -> None:
    """Write msg to stderr when ACERVATOR_DEBUG_BOOT=1, before logging exists; never raises."""
    try:
        import os as _o
        import sys as _s

        if _o.environ.get("ACERVATOR_DEBUG_BOOT") != "1":
            return
        _s.stderr.write("[boot] " + (msg % args if args else msg) + "\n")
    except Exception:  # noqa: BLE001,S110
        pass  # noqa: S110


def _crash_log_root() -> Path:
    """Return the path ``src.core.log_paths.resolve_log_root`` returns.

    ``_early_debug`` records an import failure, and ``_P.cwd`` is returned.
    """
    from pathlib import Path as _P

    try:
        from src.core.log_paths import resolve_log_root
    except Exception as _res_exc:  # noqa: BLE001
        _early_debug("log root resolver unavailable, using cwd: %s", _res_exc)
        return _P.cwd()
    return resolve_log_root()


def _check_stale_dist_binary() -> None:
    """Write STALE_DIST_WARNING.txt when dist holds bundles and none carries the source version, and delete it when one does."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        live_init = os.path.join(here, "src", "__init__.py")
        dist_root = os.path.join(here, "dist")
        if not os.path.isfile(live_init):
            return

        def _read_version(p):
            """Return the quoted ``__version__`` literal in the file at p, or None."""
            try:
                with open(p, "r", encoding="utf-8") as f:
                    for line in f:
                        s = line.strip()
                        if not s.startswith("__version__"):
                            continue
                        _, _, raw = s.partition("=")
                        raw = raw.strip()
                        quote = raw[:1]
                        if quote in ('"', "'") and raw[1:].endswith(quote):
                            return raw[1:-1]
            except Exception as _ver_exc:  # noqa: BLE001
                _early_debug("stale-binary version parse skipped %s: %s", p, _ver_exc)
            return None

        def _live_version():
            """Resolve the source tree's version, or None when it cannot be."""
            try:
                from src._version import UNKNOWN_VERSION, resolve_version

                resolved = resolve_version(here)
            except Exception as _live_exc:  # noqa: BLE001
                _early_debug("stale-binary live version skipped: %s", _live_exc)
                return None
            return None if resolved == UNKNOWN_VERSION else resolved

        def _bundle_version(internal):
            """Read a bundle's baked version, falling back to its literal."""
            try:
                from src._version import read_baked_version

                baked = read_baked_version(internal)
            except Exception as _baked_exc:  # noqa: BLE001
                _early_debug("stale-binary baked version skipped: %s", _baked_exc)
                baked = ""
            return baked or _read_version(os.path.join(internal, "src", "__init__.py"))

        def _dist_bundles():
            """Return each bundle directory name under dist and the version it holds."""
            try:
                names = sorted(os.listdir(dist_root))
            except OSError as _ls_exc:
                _early_debug("stale-binary dist listing skipped: %s", _ls_exc)
                return []
            found = []
            for name in names:
                internal = os.path.join(dist_root, name, "_internal")
                if not os.path.isdir(os.path.join(internal, "src")):
                    continue
                found.append((name, _bundle_version(internal)))
            return found

        def _marker_path():
            return _crash_log_root() / "STALE_DIST_WARNING.txt"

        def _report_clear_failure(path, exc):
            """Write a stderr notice naming the stale marker file that could not be removed."""
            try:
                stream = getattr(sys, "stderr", None)
                if stream is None:
                    return
                stream.write(
                    "ACERVATOR: the stale-binary marker could not be "
                    f"removed: {path or '<unresolved>'} ({exc}). A bundle "
                    "in dist now carries the source version, so that file "
                    "names versions that are no longer current. Delete "
                    "it by hand.\n"
                )
                stream.flush()
            except (OSError, ValueError, AttributeError) as _rep_exc:
                _early_debug("stale-binary clear notice failed: %s", _rep_exc)

        live_ver = _live_version()
        dated = [(name, ver) for name, ver in _dist_bundles() if ver]
        if not live_ver or not dated:
            return
        if not any(ver == live_ver for _name, ver in dated):
            listing = "".join(f"    dist/{n}  (built from {v})\n" for n, v in dated)
            msg = (
                "\n"
                "============================================================\n"
                "  ACERVATOR STALE BINARY WARNING\n"
                "============================================================\n"
                f"  Live source version : {live_ver}\n"
                "\n"
                "  No bundle in dist was built from this source. Launching\n"
                "  any of the bundles below runs OLD code with bugs that\n"
                "  have since been fixed:\n"
                "\n"
                f"{listing}"
                "\n"
                "  ACTION: run `python main.py` from this source tree, or\n"
                "  rebuild with BUILD.py before launching a bundle.\n"
                "============================================================\n"
            )
            sys.stderr.write(msg)
            sys.stderr.flush()
            try:
                marker_path = _marker_path()
                marker_path.parent.mkdir(parents=True, exist_ok=True)
                with open(marker_path, "w", encoding="utf-8") as f:
                    f.write(msg)
            except Exception as _mk_exc:  # noqa: BLE001
                _early_debug("stale-binary marker write failed: %s", _mk_exc)
        else:
            marker_path = None
            try:
                marker_path = _marker_path()
                if marker_path.is_file():
                    marker_path.unlink()
            except (OSError, ValueError, RuntimeError) as _rm_exc:
                _early_debug("stale-binary marker clear failed: %s", _rm_exc)
                _report_clear_failure(marker_path, _rm_exc)
    except Exception as _guard_exc:  # noqa: BLE001
        _early_debug("stale-binary guard suppressed exception: %s", _guard_exc)


import sys  # noqa: E402

_check_stale_dist_binary()

import asyncio
import atexit
import faulthandler
import logging
import os
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path


def _setup_faulthandler():
    """Enable faulthandler into a per-run log and return its open handle and path."""
    log_dir = _crash_log_root()
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        log_dir = Path.cwd()
    fh_path = log_dir / f"faulthandler_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    try:
        fh_file = open(
            fh_path, "a", buffering=1, encoding="utf-8"
        )  # noqa: SIM115 - open for the process lifetime
        fh_file.write(
            f"=== faulthandler started {datetime.now().isoformat()} "
            f"pid={os.getpid()} py={sys.version.split()[0]} "
            f"platform={sys.platform} ===\n"
        )
        fh_file.flush()
        faulthandler.enable(file=fh_file, all_threads=True)
        # faulthandler.register needs signal.SIGUSR1, which exists on Unix only.
        if hasattr(faulthandler, "register") and hasattr(
            __import__("signal"), "SIGUSR1"
        ):
            try:
                import signal

                faulthandler.register(
                    signal.SIGUSR1, file=fh_file, all_threads=True, chain=False
                )
            except (AttributeError, ValueError, OSError):
                pass
        return fh_file, fh_path
    except Exception as exc:
        sys.stderr.write(f"faulthandler setup failed: {exc}\n")
        return None, None


_FH_FILE, _FH_PATH = _setup_faulthandler()


# ProactorEventLoop, the Windows default, is incompatible with aiohttp.
if sys.platform == "win32":
    asyncio.set_event_loop(asyncio.SelectorEventLoop())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
)
logger = logging.getLogger("acervator")

# ccxt and urllib3 log every API call at DEBUG with full response headers.
for _noisy in (
    "ccxt",
    "ccxt.base",
    "ccxt.base.exchange",
    "urllib3",
    "urllib3.connectionpool",
    "urllib3.util.retry",
):
    logging.getLogger(_noisy).setLevel(logging.WARNING)


_CRASH_LOG_PATH: Optional[Path] = None


def _get_crash_log_path() -> Path:
    """Return the per-run crash log path, resolved once and cached in _CRASH_LOG_PATH."""
    global _CRASH_LOG_PATH
    if _CRASH_LOG_PATH is not None:
        return _CRASH_LOG_PATH
    log_dir = _crash_log_root()
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except Exception as _mk_exc:  # noqa: BLE001
        logger.debug("crash log dir mkdir fell back to cwd: %s", _mk_exc)
        log_dir = Path.cwd()
    _CRASH_LOG_PATH = log_dir / f"crash_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    return _CRASH_LOG_PATH


# Reentrant: a crash handler that deadlocks on itself records nothing at all.
_CRASH_LOG_LOCK = threading.RLock()
_CRASH_REPEAT_KEY: Optional[tuple[str, str]] = None
_CRASH_REPEAT_COUNT = 0
_CRASH_REPEAT_TS = ""

# The count is released at this many repeats, bounding what a kill loses.
CRASH_REPEAT_RELEASE_AT = 100


def _crash_entry(ts: str, category: str, message: str) -> str:
    """Render one crash-log entry as the timestamped line ``_write_crash_text`` appends."""
    return f"[{ts}] [{category}] [thread={threading.current_thread().name}] {message}\n"


def _release_crash_repeats() -> str:
    """Return the ``REPEAT`` entry ``_CRASH_REPEAT_COUNT`` owes, and reset it to zero."""
    global _CRASH_REPEAT_COUNT
    if _CRASH_REPEAT_COUNT <= 0:
        return ""
    category = _CRASH_REPEAT_KEY[0] if _CRASH_REPEAT_KEY else "UNKNOWN"
    entry = _crash_entry(
        _CRASH_REPEAT_TS,
        "REPEAT",
        f"previous {category} entry repeated {_CRASH_REPEAT_COUNT} more times",
    )
    _CRASH_REPEAT_COUNT = 0
    return entry


def _write_crash_text(text: str) -> None:
    """Append ``text`` to ``_get_crash_log_path`` and flush it."""
    with open(_get_crash_log_path(), "a", encoding="utf-8") as f:
        f.write(text)
        f.flush()


def _crash_log(category: str, message: str) -> None:
    """Append one timestamped entry to the crash log and flush; never raises.

    An entry equal to the one before it increments ``_CRASH_REPEAT_COUNT`` and
    is released as a ``REPEAT`` entry on the next distinct entry, at
    ``CRASH_REPEAT_RELEASE_AT``, or by ``_flush_crash_repeats`` at exit.
    """
    global _CRASH_REPEAT_KEY, _CRASH_REPEAT_COUNT, _CRASH_REPEAT_TS
    try:
        ts = datetime.now().isoformat(timespec="milliseconds")
        with _CRASH_LOG_LOCK:
            if (category, message) == _CRASH_REPEAT_KEY:
                _CRASH_REPEAT_COUNT += 1
                _CRASH_REPEAT_TS = ts
                if _CRASH_REPEAT_COUNT < CRASH_REPEAT_RELEASE_AT:
                    return
                _write_crash_text(_release_crash_repeats())
                return
            text = _release_crash_repeats() + _crash_entry(ts, category, message)
            _CRASH_REPEAT_KEY = (category, message)
            _CRASH_REPEAT_TS = ts
            _write_crash_text(text)
    except Exception as _crash_exc:  # noqa: BLE001
        logger.debug("crash log write suppressed exception: %s", _crash_exc)


def _flush_crash_repeats() -> None:
    """Release what ``_CRASH_REPEAT_COUNT`` still owes through ``_write_crash_text``; never raises."""
    try:
        with _CRASH_LOG_LOCK:
            text = _release_crash_repeats()
        if text:
            _write_crash_text(text)
    except Exception as _flush_exc:  # noqa: BLE001
        logger.debug("crash log repeat flush suppressed exception: %s", _flush_exc)


atexit.register(_flush_crash_repeats)


def _safe_type_name(value) -> str:
    """Name ``value``'s type, or return ``<unreadable>`` when even ``type`` raises."""
    try:
        return f"<unreadable {type(value).__name__}>"
    except BaseException:
        return "<unreadable>"


def _safe_repr(value) -> str:
    """Return ``repr(value)``, or ``_safe_type_name`` when ``__repr__`` raises."""
    try:
        return repr(value)
    except BaseException:
        return _safe_type_name(value)


def _safe_text(value) -> str:
    """Return ``str(value)``, or ``_safe_repr`` when ``__str__`` raises.

    Every name ``_crash_record`` prints is read through ``_safe_text``.
    """
    try:
        return str(value)
    except BaseException:
        return _safe_repr(value)


def _exc_headline(exc_type, exc_value) -> str:
    """Name an exception as ``Type: message``, reading ``exc_type`` and ``exc_value`` through ``_safe_text``."""
    try:
        name = exc_type.__name__
    except BaseException:
        name = _safe_text(exc_type)
    return f"{name}: {_safe_text(exc_value)}"


def _traceback_frames(tb) -> list[str]:
    """Name every frame of ``tb`` as ``file:line in function``.

    A frame ``_traceback_frames`` cannot read is named ``<frame unreadable>``
    and ``tb_next`` carries the walk past it.
    """
    frames = []
    while tb is not None:
        try:
            code = tb.tb_frame.f_code
            frames.append(f"{code.co_filename}:{tb.tb_lineno} in {code.co_name}")
        except BaseException:
            frames.append("<frame unreadable>")
        try:
            tb = tb.tb_next
        except BaseException:
            break
    return frames


def _frame_text(tb, _frames=_traceback_frames) -> str:
    """Render the ``_frames`` walk of ``tb``, or ``traceback unreadable`` when it raises."""
    try:
        rendered = "".join(f"    {frame}\n" for frame in _frames(tb))
    except BaseException:
        return "    traceback unreadable\n"
    return rendered or "    no traceback frames\n"


def _render_traceback(exc_type, exc_value, tb, _frames=_traceback_frames) -> str:
    """Render ``tb`` as text, or through ``_frame_text`` when ``traceback.format_exception`` raises.

    ``_frames`` reaches ``_frame_text`` so a caller can bind its own walker.
    """
    try:
        return "".join(traceback.format_exception(exc_type, exc_value, tb))
    except BaseException:  # noqa: BLE001 - the renderer must never lose the record
        return _frame_text(tb, _frames)


def _crash_record(category: str, exc_type, exc_value, tb, prefix: str = "") -> None:
    """Write one exception through ``_crash_log``, naming it with ``_exc_headline`` before ``_render_traceback`` walks ``tb``.

    ``exc_type`` and ``exc_value`` reach the file when no frame can be read.
    """
    headline = _exc_headline(exc_type, exc_value)
    try:
        body = _render_traceback(exc_type, exc_value, tb)
    except BaseException:
        body = "    traceback unreadable\n"
    _crash_log(category, f"{prefix}{headline}\n{body}")


def _install_diagnostic_hooks() -> None:
    """Install sys and threading excepthooks that write the crash log before the original sys hook.

    Each hook binds ``_crash_record`` and ``contextlib.suppress`` as default
    arguments and guards its three steps apart.
    """
    import contextlib

    _original_excepthook = sys.excepthook

    def _sys_excepthook(
        exc_type,
        exc_value,
        tb,
        _record=_crash_record,
        _headline=_exc_headline,
        _suppress=contextlib.suppress,
        _original=_original_excepthook,
    ):
        with _suppress(BaseException):
            _record("SYS_EXCEPTHOOK", exc_type, exc_value, tb)
        with _suppress(BaseException):
            logger.error("UNCAUGHT EXCEPTION: %s", _headline(exc_type, exc_value))
        with _suppress(BaseException):
            _original(exc_type, exc_value, tb)

    sys.excepthook = _sys_excepthook

    def _thread_excepthook(
        args,
        _record=_crash_record,
        _headline=_exc_headline,
        _text=_safe_text,
        _suppress=contextlib.suppress,
    ):
        thread_name = _text(getattr(getattr(args, "thread", None), "name", "unknown"))
        with _suppress(BaseException):
            _record(
                "THREAD_EXCEPTHOOK",
                args.exc_type,
                args.exc_value,
                args.exc_traceback,
                prefix=f"thread={thread_name} ",
            )
        with _suppress(BaseException):
            logger.error(
                "UNCAUGHT EXCEPTION in thread %s: %s",
                thread_name,
                _headline(args.exc_type, args.exc_value),
            )

    threading.excepthook = _thread_excepthook

    _crash_log(
        "BOOT",
        f"Diagnostic hooks installed. Python {sys.version.split()[0]} on {sys.platform}.",
    )


def _install_asyncio_handler(loop) -> None:
    """Route unhandled exceptions on loop to the crash log and logger.error."""
    import contextlib

    def _asyncio_exception_handler(
        loop,
        context,
        _record=_crash_record,
        _headline=_exc_headline,
        _text=_safe_text,
        _suppress=contextlib.suppress,
    ):
        msg = _text(context.get("message", ""))
        exc = context.get("exception")
        if exc is not None:
            with _suppress(BaseException):
                _record(
                    "ASYNCIO",
                    type(exc),
                    exc,
                    getattr(exc, "__traceback__", None),
                    prefix=f"message={msg} | ",
                )
            with _suppress(BaseException):
                logger.error(
                    "UNHANDLED ASYNCIO EXCEPTION: %s | message=%s",
                    _headline(type(exc), exc),
                    msg,
                )
            return
        _crash_log("ASYNCIO", f"message={msg} | context={_text(context)}")
        logger.error("ASYNCIO ERROR: %s", msg)

    loop.set_exception_handler(_asyncio_exception_handler)


def _install_qt_message_handler() -> None:
    """Send every Qt message to the crash log, and criticals and fatals to logger.error."""
    try:
        from PySide6.QtCore import qInstallMessageHandler, QtMsgType
    except ImportError:
        return

    _level_names = {
        QtMsgType.QtDebugMsg: "QT_DEBUG",
        QtMsgType.QtInfoMsg: "QT_INFO",
        QtMsgType.QtWarningMsg: "QT_WARNING",
        QtMsgType.QtCriticalMsg: "QT_CRITICAL",
        QtMsgType.QtFatalMsg: "QT_FATAL",
        QtMsgType.QtSystemMsg: "QT_SYSTEM",
    }

    def _qt_message_handler(msg_type, context, message):
        level = _level_names.get(msg_type, "QT_UNKNOWN")
        loc = f"{context.file}:{context.line}" if context.file else ""
        _crash_log(level, f"{message} | {loc}")
        if msg_type in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            logger.error("%s: %s", level, message)

    qInstallMessageHandler(_qt_message_handler)
    _crash_log("BOOT", "Qt message handler installed.")


def _unraisable_report(unraisable, frame_walker) -> str:
    """Render one ``sys.unraisablehook`` argument as its crash-log block."""
    exc_type = getattr(unraisable.exc_type, "__name__", unraisable.exc_type)
    lines = [
        f"[UNRAISABLE] {exc_type}: {unraisable.exc_value!r}\n",
        f"    err_msg={unraisable.err_msg!r} object={unraisable.object!r}\n",
    ]
    frames = frame_walker(unraisable.exc_traceback)
    if not frames:
        lines.append("    no traceback frames\n")
    lines.extend(f"    {frame}\n" for frame in frames)
    return "".join(lines)


def _install_unraisable_hook() -> None:
    """Record every exception the interpreter cannot propagate, by file descriptor.

    A finaliser, an exit handler and interpreter finalisation reach
    ``sys.unraisablehook``, whose default writes to ``sys.stderr``; a windowed
    frozen build has none, so the failure reaches no file. This hook binds its
    writer, its renderer and the frame walker as default arguments and writes to
    a descriptor opened at import, so it needs neither the module dictionary nor
    the error channel.
    """
    import contextlib

    try:
        report_fd = os.open(
            str(_get_crash_log_path()), os.O_WRONLY | os.O_CREAT | os.O_APPEND
        )
    except OSError as exc:
        _crash_log("BOOT", f"Unraisable-exception hook setup failed: {exc}")
        return

    _previous_hook = sys.unraisablehook

    def _unraisable_hook(
        unraisable,
        _fd=report_fd,
        _write=os.write,
        _render=_unraisable_report,
        _frames=_traceback_frames,
        _previous=_previous_hook,
        _suppress=contextlib.suppress,
    ) -> None:
        with _suppress(BaseException):
            _write(_fd, _render(unraisable, _frames).encode("utf-8", "replace"))
        with _suppress(BaseException):
            _previous(unraisable)

    sys.unraisablehook = _unraisable_hook
    _crash_log("BOOT", "Unraisable-exception hook installed.")


# Two disjoint attach points: `logging_engine` clears `acervator.propagate`.
CRASH_LOG_HANDLER_LOGGERS = ("", "acervator")


def _record_message(record: logging.LogRecord) -> str:
    """Return ``record.getMessage()`` through ``_safe_text``, or name ``record.msg`` when it raises."""
    try:
        return _safe_text(record.getMessage())
    except BaseException:
        return f"unformattable record {_safe_repr(record.msg)}"


class _CrashLogHandler(logging.Handler):
    """Write every record at ERROR and above into the crash log through ``_crash_record``.

    A broad ``except`` reporting through ``logger.error`` reaches no excepthook,
    and ``_CrashLogHandler`` reads ``sys.exc_info`` when ``record.exc_info`` is
    empty.
    """

    _last_record = None

    def emit(self, record: logging.LogRecord) -> None:
        """Record one ``logging.LogRecord``; never raises."""
        try:
            if record is self._last_record:
                return
            self._last_record = record
            self._write(record)
        except BaseException:
            _crash_log("LOG_ERROR", f"handler failed on {_safe_repr(record)}")

    def _write(self, record: logging.LogRecord) -> None:
        """Name ``record`` and the exception live at its call site in the crash log."""
        message = _record_message(record)
        exc_info = record.exc_info
        origin = "declared on the record"
        if not exc_info or exc_info[0] is None:
            exc_info = sys.exc_info()
            origin = "live at log time"
        if exc_info and exc_info[0] is not None:
            _crash_record(
                "LOG_ERROR",
                exc_info[0],
                exc_info[1],
                exc_info[2],
                prefix=f"{record.name}: {message} | exception {origin}: ",
            )
            return
        _crash_log("LOG_ERROR", f"{record.name}: {message}")


def _install_crash_log_handler() -> None:
    """Attach one ``_CrashLogHandler`` at ERROR to every name in ``CRASH_LOG_HANDLER_LOGGERS``.

    ``logging_engine`` clears ``acervator.propagate`` and the root logger alone
    never sees a record from ``acervator.gui``.
    """
    handler = _CrashLogHandler(level=logging.ERROR)
    for name in CRASH_LOG_HANDLER_LOGGERS:
        logging.getLogger(name).addHandler(handler)
    _crash_log("BOOT", "Crash-log error handler installed.")


_install_diagnostic_hooks()
_install_unraisable_hook()
_install_crash_log_handler()


def _heartbeat_path() -> Path:
    log_dir = _crash_log_root()
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        log_dir = Path.cwd()
    return log_dir / "heartbeat.txt"


def _write_heartbeat():
    """Write the current timestamp and pid to heartbeat.txt; never raises."""
    try:
        with open(_heartbeat_path(), "w", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} pid={os.getpid()}\n")
    except Exception as _hb_exc:  # noqa: BLE001
        logger.debug("heartbeat write suppressed exception: %s", _hb_exc)


# Must equal src.core.tick_driver.PUMP_INTERVAL_MS.
ASYNC_PUMP_INTERVAL_MS = 50


class PumpStallReport:
    """Reports a raising pump once per cooling-off window and names a restart past ``stall_seconds``."""

    def __init__(
        self,
        *,
        stall_seconds: float,
        cooloff_seconds: float,
        render_span,
        clock=time.monotonic,
        log: Optional[logging.Logger] = None,
    ) -> None:
        """``render_span`` turns a held span into the words ``_restart_line`` prints."""
        self._stall = float(stall_seconds)
        self._cooloff = float(cooloff_seconds)
        self._render_span = render_span
        self._clock = clock
        self._log = log if log is not None else logger
        self._lock = threading.RLock()
        self._failures = 0
        self._first_failure_at: Optional[float] = None
        self._next_report_at: Optional[float] = None
        self._reported = False
        self._restart_named = False
        self._cause = ""
        self._reports_total = 0
        self._lost_reports = 0

    @property
    def failures(self) -> int:
        """Pumps that raised since the last pump that advanced the loop."""
        with self._lock:
            return self._failures

    @property
    def restart_named(self) -> bool:
        """True once ``_restart_line`` has been written for the current run of failures."""
        with self._lock:
            return self._restart_named

    @property
    def reports_total(self) -> int:
        """Lines written since process start."""
        with self._lock:
            return self._reports_total

    @property
    def lost_reports(self) -> int:
        """Lines the logging subsystem itself refused."""
        with self._lock:
            return self._lost_reports

    def note_failure(self, exc: BaseException) -> bool:
        """Record one raising pump and answer whether this call wrote a line."""
        with self._lock:
            now = self._clock()
            self._failures += 1
            self._cause = _exc_headline(type(exc), exc)
            if self._first_failure_at is None:
                self._first_failure_at = now
            held = now - self._first_failure_at
            if held >= self._stall and not self._restart_named:
                self._restart_named = True
                self._reported = True
                self._next_report_at = now + self._cooloff
                self._emit(logging.ERROR, self._restart_line(held))
                return True
            if self._next_report_at is not None and now < self._next_report_at:
                return False
            line = (
                self._still_stopped_line(held)
                if self._reported
                else self._stopped_line()
            )
            self._reported = True
            self._next_report_at = now + self._cooloff
            self._emit(logging.ERROR, line)
            return True

    def note_success(self) -> bool:
        """Record one advancing pump and answer whether ``_running_line`` was written."""
        if not self._reported and self._failures == 0:
            return False
        with self._lock:
            wrote = False
            if self._reported:
                self._emit(logging.WARNING, self._running_line())
                wrote = True
            self._failures = 0
            self._first_failure_at = None
            self._next_report_at = None
            self._reported = False
            self._restart_named = False
            return wrote

    def _emit(self, level: int, message: str) -> None:
        """Write one finished line; a logging failure counts in ``_lost_reports`` and never escapes."""
        self._reports_total += 1
        try:
            self._log.log(level, "%s", message)
        except Exception:  # noqa: BLE001 - reporting must not break the pump slot
            self._lost_reports += 1

    def _stopped_line(self) -> str:
        return (
            "BACKGROUND WORK STOPPED - the loop that runs every bot's venue "
            "reads was not advanced. Every bot stops reading its venue and "
            "every figure on screen keeps its last value. "
            f"Cause: {self._cause}"
        )

    def _still_stopped_line(self, held_s: float) -> str:
        return (
            "BACKGROUND WORK STILL STOPPED - the loop that runs every bot's "
            f"venue reads has not advanced for {self._render_span(held_s)}. "
            f"Since the first failure: {self._failures} pump(s) raised. "
            f"Cause: {self._cause}"
        )

    def _restart_line(self, held_s: float) -> str:
        return (
            "RESTART NEEDED - the loop that runs every bot's venue reads has "
            f"not advanced for {self._render_span(held_s)}, over "
            f"{self._failures} pump(s). Nothing recovers it while the platform "
            "runs. Close the platform and start it again. "
            f"Cause: {self._cause}"
        )

    def _running_line(self) -> str:
        return (
            "BACKGROUND WORK RUNNING AGAIN - the loop that runs every bot's "
            f"venue reads is advancing again after {self._failures} pump(s) "
            "raised."
        )


def _make_async_pump_timer(
    loop: asyncio.AbstractEventLoop, interval_ms: int = ASYNC_PUMP_INTERVAL_MS
) -> QTimer:
    """Return a PreciseTimer QTimer calling tick_driver.pump_once(loop) every interval_ms.

    A raising ``pump_once`` reaches ``loop.call_exception_handler``, which
    ``_install_asyncio_handler`` points at the crash log, and does not escape
    the slot.
    """
    from PySide6.QtCore import Qt, QTimer

    from src.core.tick_driver import pump_once
    from src.exchange.fetch_stall import STALL_THRESHOLD_SECONDS, span_words
    from src.exchange.lazy_singleton import DEFAULT_BASE_COOLOFF_S

    stall_report = PumpStallReport(
        stall_seconds=STALL_THRESHOLD_SECONDS,
        cooloff_seconds=DEFAULT_BASE_COOLOFF_S,
        render_span=span_words,
    )

    def pump_async():
        try:
            pump_once(loop)
        except Exception as exc:
            if stall_report.note_failure(exc):
                loop.call_exception_handler(
                    {
                        "message": "asyncio pump raised; the loop was not advanced",
                        "exception": exc,
                    }
                )
        else:
            stall_report.note_success()

    timer = QTimer()
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    timer.setInterval(interval_ms)
    timer.timeout.connect(pump_async)
    return timer


GC_TICK_INTERVAL_MS = 5000
GC_FULL_EVERY_TICKS = 12


def periodic_gc_generation(tick: int) -> int:
    """Return the gc generation the periodic collection reads on tick, counted from 1.

    Generation 0 falls on every tick, so a collection still happens at the
    timer's own cadence. A full generation 2 pass reads every live object, and
    so every page the heap occupies; it falls on one tick in
    ``GC_FULL_EVERY_TICKS``.
    """
    return 2 if tick % GC_FULL_EVERY_TICKS == 0 else 0


def build_instance_guard(state_mgr, app_version: str):
    """Return an InstanceGuard pointed at ``state_mgr.config_dir``.

    The fleet and the guard read one directory, so no caller derives a
    second location of its own.
    """
    from src.core.instance_guard import InstanceGuard

    return InstanceGuard(state_mgr.config_dir, app_version=app_version)


def autostart_gate(
    guard, decision, ask_consent, on_withheld, on_granted, fleet_sealed=False
) -> bool:
    """Answer whether the fleet may auto-start, and never start it here.

    ``on_withheld`` takes the refusal reason and ``on_granted`` the grant
    reason, a False answer means no bot may be started, and a True
    *fleet_sealed* makes ``authorise_auto_start`` refuse before any consent.
    """
    from src.core.instance_guard import AUTHORISED_ALREADY_OWNER, authorise_auto_start

    authorised, why = authorise_auto_start(
        guard, decision, ask_consent, fleet_sealed=fleet_sealed
    )
    if not authorised:
        on_withheld(why)
        return False
    if why != AUTHORISED_ALREADY_OWNER:
        on_granted(why)
    return True


def drain_pending_tasks(loop: asyncio.AbstractEventLoop) -> int:
    """Cancel every unfinished task on ``loop`` and await it, returning the count.

    Called before ``loop.close()`` so no task is destroyed while pending.
    """
    pending = [task for task in asyncio.all_tasks(loop) if not task.done()]
    if not pending:
        return 0
    for task in pending:
        task.cancel()
    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    return len(pending)


BRIDGE_FLAG = "--bridge"


def bridge_requested(argv) -> bool:
    """Answer whether ``argv`` carries ``BRIDGE_FLAG``."""
    return BRIDGE_FLAG in list(argv or [])


def build_live_system(bot_manager, settings_manager=None):
    """Return the ``LiveSystem`` the bridge surfaces read this process through."""
    from src.core.desktop_bridge import LiveSystem

    return LiveSystem(bot_manager=bot_manager, settings_manager=settings_manager)


def wire_history_publisher(live, window):
    """Publish the History tab's trades into ``live`` on every refresh.

    Returns the connected slot, or None when ``window`` has no
    ``_history_tab`` carrying ``history_refreshed``.
    """
    tab = getattr(window, "_history_tab", None)
    signal = getattr(tab, "history_refreshed", None)
    if signal is None:
        return None

    def publish_history(trades) -> None:
        live.publish(
            "history",
            trades=list(trades or []),
            last_fetched_ts=float(getattr(tab, "_last_fetched_ts", 0.0) or 0.0),
        )

    signal.connect(publish_history)
    return publish_history


def start_bridge(live):
    """Serve the desktop bridge on this process's own stdin and stdout.

    ``sys.stdout`` is rebound to ``sys.stderr`` before the first request is
    read. ``serve_and_push`` returns the thread answering requests and gives
    ``live`` the channel that writes each later ``publish`` down the same pipe.
    """
    from src.core.desktop_bridge import build_registry, serve_and_push

    channel = sys.stdout.buffer
    sys.stdout = sys.stderr
    return serve_and_push(sys.stdin.buffer, channel, build_registry(live), live)


def main() -> int:
    """Build the Qt application, show the window, run the event loop and return its exit code."""

    # _ACERVATOR_TEST_EXIT_IMMEDIATELY=1 returns 0 before any GUI is built.
    import os as _os

    if _os.environ.get("_ACERVATOR_TEST_EXIT_IMMEDIATELY") == "1":
        sys.stderr.write("test hook: main() entered, exiting 0\n")
        return 0

    from src import __version__ as _acervator_version

    import importlib.util

    _missing = []
    for _mod, _pip in [
        ("ccxt", "ccxt"),
        ("cryptography", "cryptography"),
        ("aiohttp", "aiohttp"),
        ("numpy", "numpy"),
    ]:
        if importlib.util.find_spec(_mod) is None:
            _missing.append(_pip)
    if _missing:
        logger.warning(
            "Missing packages: %s — install via: pip install %s",
            ", ".join(_missing),
            " ".join(_missing),
        )

    if importlib.util.find_spec("psutil") is None:
        import sys as _sys
        import subprocess as _sp

        logger.info(
            "psutil not found — attempting silent install via "
            "`%s -m pip install psutil>=5.9.0`",
            _sys.executable,
        )
        try:
            r = _sp.run(
                [_sys.executable, "-m", "pip", "install", "--quiet", "psutil>=5.9.0"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if r.returncode == 0:
                importlib.invalidate_caches()
                if importlib.util.find_spec("psutil") is not None:
                    logger.info("psutil installed successfully at startup.")
                else:
                    logger.warning(
                        "pip reported success but psutil still not "
                        "importable — Nuclear mode will offer in-app "
                        "install dialog on first use."
                    )
            else:
                logger.warning(
                    "Silent psutil install failed (rc=%d). Nuclear mode "
                    "will offer in-app install dialog on first use. "
                    "stderr: %s",
                    r.returncode,
                    (r.stderr or "")[:400],
                )
        except Exception as _e:
            logger.warning(
                "Silent psutil install errored (%s: %s). Nuclear mode "
                "will offer in-app install dialog on first use.",
                type(_e).__name__,
                _e,
            )

    try:
        from src.trading.stone_tablets import get_registry as _get_st_reg

        _st = _get_st_reg()
        _cov = _st.coverage_summary()
        logger.info(
            "Stone Tablets: %d tablet(s) covering %d asset(s)",
            sum(c.tablet_count for c in _cov),
            len(_cov),
        )
        _stale = _st.stale_assets(threshold_days=2)
        if _stale:
            logger.info(
                "Stone Tablets: %d asset(s) stale (last candle " ">2d old): %s",
                len(_stale),
                ", ".join(_stale[:10]),
            )
    except Exception as _st_exc:  # noqa: BLE001
        logger.warning(
            "Stone Tablets registry init failed at boot: %s "
            "(sim replay will need to fetch on demand)",
            _st_exc,
        )

    from src.core.settings import SettingsManager
    from src.core.logging_engine import LogManager
    from src.core.encryption import (
        KeyringManager,
    )
    from src.core.event_bus import get_event_bus
    from src.core.price_age import read_limit_from
    from src.exchange.api_access import venue_class
    from src.trading.bot_container import BotManager

    settings = SettingsManager()
    read_limit_from(settings)
    log_manager = LogManager()
    KeyringManager()  # constructed for its side effect
    bus = get_event_bus()
    bot_manager = BotManager()
    bot_manager.set_venue_class_reader(venue_class)

    # Trade fills reach trade.log only through this wiring.
    log_manager.attach_to_bus(bus)

    def _resolve_bot_symbol(bot_id: str) -> str:
        try:
            bot = (
                bot_manager.get_bot(bot_id) if hasattr(bot_manager, "get_bot") else None
            )
            if bot is None:
                bot = (
                    bot_manager._bots.get(bot_id)
                    if hasattr(bot_manager, "_bots")
                    else None
                )
            if bot is not None and hasattr(bot, "config"):
                return str(getattr(bot.config, "symbol", "") or "")
        except Exception as _res_exc:  # noqa: BLE001
            logger.debug("symbol resolver skipped bot_id %r: %s", bot_id, _res_exc)
        return ""

    if hasattr(log_manager, "set_symbol_resolver"):
        log_manager.set_symbol_resolver(_resolve_bot_symbol)

    log_manager.info(f"Acervator v{_acervator_version} starting")
    log_manager.info(
        f"Startup cleanup: {PYCACHE_SWEEP_KEPT} compiled file(s) kept, "
        f"{PYCACHE_SWEEP_REBUILT} rebuilt, {PYCACHE_SWEEP_DELETED} deleted, "
        f"{PYCACHE_SWEEP_FAILED} failed in {PYCACHE_SWEEP_S:.3f}s across "
        f"{', '.join(PROGRAM_CODE_DIRS)}. A kept file carries its source's hash, "
        f"which the interpreter rechecks on every import."
    )

    try:
        from src.core.signal_contract import install_process_sink

        _sig_sink = install_process_sink()
        if _sig_sink is not None:
            log_manager.info(f"Signal collection active -> {_sig_sink.path}")
    except Exception as _sig_exc:  # noqa: BLE001
        log_manager.warning(f"Signal collection unavailable: {_sig_exc}")

    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
    except ImportError:
        logger.error(
            "PySide6 is required for the GUI. "
            "Install via: pip install PySide6 --break-system-packages"
        )
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("Acervator")
    app.setApplicationVersion(_acervator_version)

    from src.gui import tooltips

    tooltips.install(app)

    _install_qt_message_handler()

    import gc as _gc
    import itertools

    _gc.disable()
    _gc_ticks = itertools.count(1)

    def _collect_periodically() -> None:
        _gc.collect(periodic_gc_generation(next(_gc_ticks)))

    _gc_timer = QTimer()
    _gc_timer.timeout.connect(_collect_periodically)
    _gc_timer.start(GC_TICK_INTERVAL_MS)
    log_manager.info(
        "automatic GC disabled; periodic gc.collect() "
        "scheduled on GUI thread (5s cadence). Mitigates the CCXT-"
        "worker-thread access violation pattern."
        " Each tick collects generation 0; the full generation 2 pass falls on "
        f"one tick in {GC_FULL_EVERY_TICKS}."
    )
    # A parentless timer needs a module-level reference to stay alive.
    globals()["_persistent_gc_timer"] = _gc_timer

    from src.gui.theme_engine import (
        DEFAULT_THEME_NAME,
        THEME_ACCENT,
        ThemeManager,
        stored_accent,
        stored_theme,
    )

    theme_mgr = ThemeManager()
    stored_name = settings.get("theme", DEFAULT_THEME_NAME)
    theme_name = stored_theme(stored_name)
    if theme_name != stored_name:
        log_manager.warning(
            f"Stored theme {stored_name!r} is not a known theme; "
            f"painting {theme_name}"
        )
    stored_hex = settings.get("accent_color", THEME_ACCENT)
    accent = stored_accent(stored_hex)
    if not accent and str(stored_hex).strip():
        log_manager.warning(
            f"Stored accent colour {stored_hex!r} is not a hex colour; "
            f"painting the {theme_name} accent"
        )
    theme_mgr.apply_theme(theme_name, app, accent)

    stored_version = settings.get("app_version", "")
    current_version = _acervator_version

    if not settings.get("username", ""):
        log_manager.info("First run — no stored name, no wizard")

    if stored_version != current_version:
        settings.set("app_version", current_version)
        log_manager.info(f"Version updated {stored_version} -> {current_version}")

    from src.gui.main_window import MainWindow
    from src.core.state_manager import (
        FLEET_SEALED_NOTE,
        LAUNCH_LOCKED,
        PROBE_HAS_BOTS,
        StateManager,
    )
    from src.core.notifications import get_notification_manager

    state_mgr = StateManager()
    bot_manager.set_state_manager(state_mgr)

    # Before restore, so a restored bot votes with the stored weights.
    from src.trading.ta_engine import weights_from_settings

    bot_manager.set_ta_weights(
        weights_from_settings(settings.get("ta_indicator_weights", {}))
    )

    # Before the first fill: get_sound_engine holds SoundConfig defaults until
    # something pushes the stored group.
    from src.core.sound_engine import get_sound_engine, sound_config_from_settings

    get_sound_engine().update_config(
        sound_config_from_settings(settings.get("sound", {}))
    )

    # Before the first fill: get_sms_engine holds SMSConfig defaults until
    # something pushes the stored group.
    from src.core.sms_engine import (
        SETTINGS_GROUP,
        get_sms_engine,
        sms_config_from_settings,
    )

    get_sms_engine().update_config(
        sms_config_from_settings(settings.get(SETTINGS_GROUP, {}))
    )

    _preflight = state_mgr.preflight_snapshot()
    if _preflight:
        log_manager.info(
            f"Preflight: {len(_preflight)} state file(s) copied aside "
            f"before restore"
        )
    _damaged = state_mgr.diff_primary_vs_backup()
    if _damaged:
        log_manager.warning(
            f"Preflight: {len(_damaged)} bot(s) exist in the backup but "
            f"NOT in the primary state file: {', '.join(_damaged[:5])}"
        )

    from src.exchange.data_pool import get_data_pool

    data_pool = get_data_pool()
    bot_manager.set_data_pool(data_pool)

    # Builds the notification manager, which subscribes to fills.
    get_notification_manager()

    # Before the window, so both Quick Routing groups read the saved Dynamic ReWire group.
    from src.trading.dynamic_rewire import PASS_CHECK_MS, DynamicRewire, install_rewire

    rewire = install_rewire(DynamicRewire.for_fleet(settings, bot_manager, bus))
    rewire_timer = QTimer()
    rewire_timer.timeout.connect(rewire.tick)
    rewire_timer.start(PASS_CHECK_MS)

    crypto_window = MainWindow(
        bot_manager=bot_manager,
        settings_manager=settings,
    )
    from src.gui.main_tabs.trading_tab_surface import exchange_display_name

    for exch in settings.list_exchanges():
        exchange_id = exch.get("exchange_id", "")
        if not exchange_id:
            continue
        crypto_window.add_exchange_tab(exchange_id, exchange_display_name(exch))

    live_system = build_live_system(bot_manager, settings)
    if wire_history_publisher(live_system, crypto_window) is None:
        log_manager.warning(
            "History tab exposed no history_refreshed signal; the desktop "
            "bridge serves this process's bots and no live trades."
        )
    from src.core.desktop_bridge import follow_fills

    follow_fills(live_system, bus)
    if bridge_requested(sys.argv):
        try:
            live_system.bind_presses(crypto_window.livePressAsked.emit)
            start_bridge(live_system)
            log_manager.info(
                "Desktop bridge serving on this process's stdin and stdout."
            )
        except Exception as _bridge_exc:  # noqa: BLE001
            log_manager.warning(
                f"Desktop bridge not started: {_bridge_exc}. The GUI runs "
                f"unchanged and the shell reaches no backend."
            )
    # Read unconditionally below; assigned only inside the restore branch.
    _autostart_bot_count = 0
    _fleet_launch = state_mgr.launch_classification()
    _fleet_probe = state_mgr.probe()
    if _fleet_launch == LAUNCH_LOCKED:
        log_manager.warning(FLEET_SEALED_NOTE)
    if _fleet_probe == PROBE_HAS_BOTS:
        saved = state_mgr.load_state()
        bot_count = len(saved.get("bots", {}))
        if bot_count > 0:
            log_manager.info(f"Restoring {bot_count} bots from saved state...")
            restored = bot_manager.restore_bots_from_state(saved)
            if restored:
                crypto_window._status_log.log(
                    f"Restored {len(restored)} bot(s) from previous session", "info"
                )
        try:
            wire_count = bot_manager.restore_smart_wires_from_state(saved)
            if wire_count:
                crypto_window._status_log.log(
                    f"Restored {wire_count} Smart Wire(s) from previous " f"session",
                    "info",
                )
        except Exception as _wexc:
            log_manager.warning(f"Smart Wire restore raised: {_wexc}")

        # The start runs from the splash callback below, not here.
        _autostart_bot_count = len(
            [
                b
                for b in bot_manager._bots.values()
                if b.state.value in ("idle", "stopped")
            ]
        )
        if _autostart_bot_count > 0:
            log_manager.info(
                f"Will auto-start {_autostart_bot_count} bot(s) "
                f"after splash screen completes..."
            )

    instance_guard = build_instance_guard(state_mgr, current_version)
    instance_decision = instance_guard.evaluate(_autostart_bot_count)
    if instance_decision.permits_auto_start:
        instance_guard.take_ownership()
    else:
        log_manager.warning(
            f"Instance guard: auto-start WITHHELD ({instance_decision.verdict}). "
            f"{instance_decision.detail}"
        )

    from PySide6.QtWidgets import QWidget as _QW
    from PySide6.QtGui import QFont, QColor, QPainter, QLinearGradient
    from PySide6.QtCore import Qt, QRectF

    class SplashScreen(_QW):
        """Frameless splash with phased fade-in, glow, and fade-out."""

        def __init__(self, target_window):
            super().__init__(None)
            self.setWindowFlags(
                Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen
            )
            self.setAttribute(Qt.WA_DeleteOnClose)
            self.setAttribute(Qt.WA_TranslucentBackground, False)
            self._target = target_window
            self._t = 0.0
            self._phase = "fadein"
            # Set by main(); called 750 ms after the splash closes.
            self._on_finished_callback = None

            from PySide6.QtWidgets import QApplication

            screen = QApplication.primaryScreen()
            if screen:
                self.setGeometry(screen.geometry())
            else:
                geo = target_window.frameGeometry()
                self.setGeometry(geo)

            self._timer = QTimer(self)
            self._timer.timeout.connect(self._tick)
            self._timer.start(25)

        def _tick(self):
            self._t += 0.025
            if self._phase == "fadein" and self._t >= 2.0:
                self._phase = "glow"
            elif self._phase == "glow" and self._t >= 6.0:
                self._phase = "fadeout"
            elif self._phase == "fadeout" and self._t >= 8.5:
                self._timer.stop()
                self.close()
                cb = self._on_finished_callback
                if cb is not None:
                    QTimer.singleShot(750, cb)
                return
            self.update()

        def _ease(self, t, start, end, duration):
            x = max(0, min(1, (self._t - start) / duration))
            return x * x * (3 - 2 * x)

        def paintEvent(self, _event):
            import math
            from src import __version__
            from PySide6.QtGui import QPen
            from src.gui.main_tabs import splash_screen_painter as splash_painter

            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            w, h = self.width(), self.height()
            t = self._t

            if t < 1.0:
                master = t
            elif t > 6.0:
                master = max(0, 1.0 - (t - 6.0) / 2.5)
            else:
                master = 1.0
            a = int(master * 255)

            p.setPen(Qt.NoPen)
            bg = QLinearGradient(0, 0, w * 0.3, h)
            bg.setColorAt(0.0, QColor(8, 8, 18, a))
            bg.setColorAt(0.3, QColor(6, 6, 14, a))
            bg.setColorAt(0.7, QColor(8, 8, 20, a))
            bg.setColorAt(1.0, QColor(6, 6, 14, a))
            p.fillRect(0, 0, w, h, bg)

            if a > 30:
                p.setPen(QColor(255, 255, 255, min(8, a // 20)))
                for y in range(0, h, 3):
                    p.drawLine(0, y, w, y)

            cx, cy = w / 2, h / 2

            logo_a = int(min(1, max(0, (t - 0.2) / 1.0)) * a)
            title_a = int(min(1, max(0, (t - 0.8) / 0.7)) * a)
            sub_a = int(min(1, max(0, (t - 1.2) / 0.6)) * a)
            cred_a = int(min(1, max(0, (t - 1.5) / 0.8)) * a)

            logo_y = cy - 110
            spin = t * 15
            pulse = 1.0 + 0.05 * math.sin(t * 2.5)

            splash_painter.replay(
                p,
                splash_painter.mark_ops(
                    cx,
                    logo_y + splash_painter.surface.MARK_OFFSET_Y,
                    logo_a,
                    spin,
                    pulse,
                    t,
                ),
            )

            glow_i = int(60 + 30 * math.sin(t * 2.0))
            p.setPen(QColor(0, 255, 210, min(title_a, glow_i + 140)))
            p.setFont(QFont("Segoe UI", 32, QFont.Bold))
            p.drawText(QRectF(0, cy - 25, w, 45), Qt.AlignCenter, "ACERVATOR")

            line_w = min(200, int(200 * min(1, max(0, (t - 1.0) / 0.5))))
            if line_w > 5:
                pen2 = QPen(QColor(0, 255, 238, sub_a))
                pen2.setWidthF(1.5)
                p.setPen(pen2)
                p.drawLine(
                    int(cx - line_w / 2),
                    int(cy + 22),
                    int(cx + line_w / 2),
                    int(cy + 22),
                )

            p.setPen(QColor(140, 155, 210, sub_a))
            p.setFont(QFont("Segoe UI", 12))
            p.drawText(
                QRectF(0, cy + 30, w, 22),
                Qt.AlignCenter,
                "An Accumulation Trading Platform",
            )

            p.setPen(QColor(90, 150, 255, sub_a))
            p.setFont(QFont("Consolas", 9))
            p.drawText(QRectF(0, cy + 55, w, 16), Qt.AlignCenter, f"v{__version__}")

            p.setPen(QColor(140, 140, 170, cred_a))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(
                QRectF(0, cy + 90, w, 16),
                Qt.AlignCenter,
                "Designed, prompted, and engineered by",
            )
            p.setPen(QColor(255, 200, 80, cred_a))
            p.setFont(QFont("Segoe UI", 13, QFont.Bold))
            p.drawText(
                QRectF(0, cy + 108, w, 24), Qt.AlignCenter, "Ekthelius the Accumulator"
            )
            p.setPen(QColor(180, 170, 140, int(cred_a * 0.7)))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(
                QRectF(0, cy + 132, w, 16), Qt.AlignCenter, "a.k.a. Anthony L. Brown"
            )

            p.setPen(QColor(140, 140, 170, cred_a))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(
                QRectF(0, cy + 160, w, 16),
                Qt.AlignCenter,
                "Built, simulated, tested, and verified by",
            )
            p.setPen(QColor(120, 160, 255, cred_a))
            p.setFont(QFont("Segoe UI", 12, QFont.Bold))
            p.drawText(
                QRectF(0, cy + 178, w, 20), Qt.AlignCenter, "Claude of Anthropic"
            )

            if t > 3.0:
                hint_a = int(min(1, (t - 3.0) / 0.5) * 80)
                p.setPen(QColor(80, 80, 110, hint_a))
                p.setFont(QFont("Segoe UI", 8))
                p.drawText(
                    QRectF(0, h - 30, w, 16),
                    Qt.AlignCenter,
                    "click anywhere to continue",
                )

            p.end()

        def mousePressEvent(self, _event):
            self._t = 6.0
            self._phase = "fadeout"

    crypto_window.showMaximized()
    crypto_window.raise_()

    _splash = SplashScreen(crypto_window)
    _splash.show()

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    crypto_window.set_async_loop(loop)
    try:
        bot_manager.set_async_loop(loop)
    except Exception as _bm_loop_exc:
        log_manager.warning(
            f"BotManager.set_async_loop wiring failed: "
            f"{_bm_loop_exc}. Falling back to legacy throwaway-loop "
            f"bootstrap pattern (cross-loop Lock risk)."
        )

    try:
        from src.exchange.fleet_clock import BLOCK_S

        if bot_manager.start_ticker_refresher():
            log_manager.info(
                f"Bulk market refresher started (every {BLOCK_S:.1f}s block)."
            )
    except Exception as _tr_exc:
        log_manager.warning(
            f"Bulk ticker refresher not started: {_tr_exc}. Bots keep "
            f"their individual fetch path; Ammo refreshes at each bot's "
            f"read-rate cadence."
        )
    if not bot_manager.start_cycle_reader():
        log_manager.warning(
            "Market cycle reader not started; CYCLES and CYCLE TIME read no "
            "band touches this run."
        )

    _install_asyncio_handler(loop)

    async_timer = _make_async_pump_timer(loop)
    async_timer.start()

    # acervator_watchdog.py polls this file's mtime.
    _write_heartbeat()
    heartbeat_timer = QTimer()
    heartbeat_timer.timeout.connect(_write_heartbeat)
    heartbeat_timer.start(2000)

    def periodic_save():
        bot_manager.save_all_state()

    save_timer = QTimer()
    save_timer.timeout.connect(periodic_save)
    save_timer.start(60000)

    def _log_withheld_for(decision, count: int, why: str) -> None:
        """Record in ``log_manager`` and the Console that *count* bot(s) stay idle."""
        log_manager.warning(
            f"Auto-start WITHHELD ({why}, verdict "
            f"{decision.verdict}). "
            f"{count} bot(s) stay IDLE."
        )
        crypto_window._status_log.log(
            f"Auto-start withheld: {decision.headline} "
            f"Bots remain idle; start them from the Start All "
            f"button when this machine should own the fleet.",
            "warning",
        )

    def _log_granted_for(decision, why: str) -> None:
        """Record in ``log_manager`` that *decision* gave this machine ownership."""
        log_manager.warning(
            f"Instance guard: ownership granted to this machine "
            f"({decision.identity.label}) by {why}. "
            f"Auto-start proceeds."
        )

    def _fleet_is_sealed() -> bool:
        """Answer whether ``state_mgr`` reads ``LAUNCH_LOCKED`` at this moment."""
        return state_mgr.launch_classification() == LAUNCH_LOCKED

    def _eligible_bot_count() -> int:
        """Count the ``bot_manager`` bots ``run_fleet_sequence`` would start."""
        return len(
            [
                b
                for b in bot_manager._bots.values()
                if b.state.value in ("idle", "stopped")
            ]
        )

    def _trigger_auto_restart():
        try:
            from src.gui.instance_consent_dialog import ask_for_consent

            if not autostart_gate(
                instance_guard,
                instance_decision,
                lambda d: ask_for_consent(d, parent=crypto_window),
                lambda why: _log_withheld_for(
                    instance_decision, _autostart_bot_count, why
                ),
                lambda why: _log_granted_for(instance_decision, why),
                fleet_sealed=_fleet_is_sealed(),
            ):
                return
            if not crypto_window.run_fleet_sequence("start"):
                log_manager.info("Auto-restart: no eligible bots, skipping.")
        except Exception as exc:
            log_manager.warning(
                f"Auto-restart trigger raised: {exc}. "
                f"Bots remain in IDLE; operator can start manually via "
                f"Start All button."
            )

    def _hold_fleet_for_unlock() -> None:
        """Record the locked boot that ``authorise_auto_start`` refuses.

        ``MainWindow.hold_fleet_for_unlock`` puts the reason in the Console
        whatever the gate raises, and no consent is asked.
        """
        from src.core.instance_guard import (
            WITHHELD_FLEET_SEALED,
            authorise_auto_start,
        )

        why = WITHHELD_FLEET_SEALED
        try:
            from src.gui.instance_consent_dialog import ask_for_consent

            _, why = authorise_auto_start(
                instance_guard,
                instance_decision,
                lambda d: ask_for_consent(d, parent=crypto_window),
                fleet_sealed=True,
            )
        except Exception as exc:
            log_manager.warning(
                f"Locked-boot gate raised: {exc}. The fleet stays sealed "
                f"and no bot is loaded."
            )
        crypto_window.hold_fleet_for_unlock(why)

    def _start_fleet_after_unlock() -> None:
        """Re-gate and start the fleet ``MainWindow.unlock_fleet`` has just loaded.

        ``InstanceGuard.evaluate`` is asked again with ``_eligible_bot_count``,
        because the launch asked it with a fleet of none.
        """
        try:
            from src.gui.instance_consent_dialog import ask_for_consent

            eligible = _eligible_bot_count()
            decision = instance_guard.evaluate(eligible)
            if not autostart_gate(
                instance_guard,
                decision,
                lambda d: ask_for_consent(d, parent=crypto_window),
                lambda why: _log_withheld_for(decision, eligible, why),
                lambda why: _log_granted_for(decision, why),
                fleet_sealed=_fleet_is_sealed(),
            ):
                return
            if not crypto_window.run_fleet_sequence("start"):
                log_manager.info("Unlocked fleet: no eligible bots, skipping.")
        except Exception as exc:
            log_manager.warning(
                f"Fleet start after unlock raised: {exc}. "
                f"Bots remain in IDLE; operator can start manually via "
                f"Start All button."
            )

    def _ask_for_unlock() -> None:
        """Raise the unlock screen over the drawn window and record what it answered.

        ``src/gui/fleet_unlock_dialog.py, in ask_for_unlock`` hands the typed
        password to ``MainWindow.unlock_fleet``, which runs
        ``_start_fleet_after_unlock`` on its own; a screen that cannot be shown
        leaves the fleet sealed and no bot is started.
        """
        try:
            from src.gui.fleet_unlock_dialog import ask_for_unlock

            if not ask_for_unlock(crypto_window, parent=crypto_window):
                log_manager.warning(
                    "Fleet unlock not given. The fleet stays sealed; the "
                    "screen reopens from Settings, User tab, Fleet Lock."
                )
        except Exception as exc:
            log_manager.warning(
                f"Fleet unlock screen raised: {exc}. The fleet stays sealed "
                f"and no bot is loaded."
            )

    crypto_window.set_fleet_start_callback(_start_fleet_after_unlock)

    from src.core.fleet_import import fleet_on_disk

    def _leave_imported_fleet_idle() -> None:
        """The fleet start ``MainWindow.unlock_fleet`` runs for an imported fleet."""
        crypto_window._status_log.log(
            "The imported fleet is open. Every bot is Idle, and none starts "
            "until you start it.",
            "info",
        )

    def _load_imported_fleet() -> None:
        """Restore the fleet ``import_fleet`` wrote, every bot Idle and none started.

        A sealed import runs ``_hold_fleet_for_unlock`` and ``_ask_for_unlock``,
        with ``_leave_imported_fleet_idle`` as the start the unlock runs.
        """
        if state_mgr.launch_classification() == LAUNCH_LOCKED:
            crypto_window.set_fleet_start_callback(_leave_imported_fleet_idle)
            _hold_fleet_for_unlock()
            _ask_for_unlock()
            return
        saved = state_mgr.load_state()
        restored = bot_manager.restore_bots_from_state(saved)
        crypto_window._status_log.log(
            f"Imported fleet: {len(restored)} of {len(saved.get('bots', {}))} "
            f"bot(s) loaded. Every bot is Idle, and none starts until you "
            f"start it.",
            "success",
        )
        try:
            wire_count = bot_manager.restore_smart_wires_from_state(saved)
        except Exception as _wexc:
            log_manager.warning(f"Smart Wire restore after import raised: {_wexc}")
            wire_count = 0
        if wire_count:
            crypto_window._status_log.log(
                f"{wire_count} Smart Wire(s) loaded with the imported fleet.",
                "info",
            )

    def _offer_fleet_import() -> None:
        """Raise the first-run screen while ``fleet_on_disk`` answers False.

        ``save_timer`` stops while the screen is open, so ``periodic_save``
        writes no empty fleet before the picked file is checked.
        """
        if fleet_on_disk():
            return
        save_timer.stop()
        try:
            from src.gui.fleet_import_dialog import ask_for_import

            outcome = ask_for_import(parent=crypto_window)
        except Exception as exc:
            log_manager.warning(f"Fleet import screen raised: {exc}.")
            outcome = None
        finally:
            save_timer.start()
        if outcome is None:
            log_manager.info(
                "New instance: no fleet imported, and the platform runs with "
                "no bots."
            )
            return
        log_manager.info(outcome.sentence)
        try:
            _load_imported_fleet()
        except Exception as exc:
            log_manager.warning(
                f"Imported fleet restore raised: {exc}. The fleet file is "
                f"written, and the next launch restores it."
            )

    if _fleet_launch == LAUNCH_LOCKED:
        _hold_fleet_for_unlock()
        try:
            _splash._on_finished_callback = _ask_for_unlock
        except Exception:
            QTimer.singleShot(9500, _ask_for_unlock)
    elif _autostart_bot_count > 0:
        # The splash schedules this on close; the timer is the fallback.
        try:
            _splash._on_finished_callback = _trigger_auto_restart
        except Exception:
            QTimer.singleShot(9500, _trigger_auto_restart)
    elif not fleet_on_disk():
        try:
            _splash._on_finished_callback = _offer_fleet_import
        except Exception:
            QTimer.singleShot(9500, _offer_fleet_import)

    from src.gui.main_tabs import start_all_progress_surface as _start_all
    from src.trading.stone_tablets.catch_up import catch_up_after_boot, get_keeper

    def _trading_connectors() -> list:
        """Every connector ``crypto_window`` and the bots hold, read at each ask."""
        held = dict(getattr(crypto_window, "_exchange_connectors", {}) or {})
        bots = list(bot_manager._bots.values())
        return [*held.values(), *(getattr(bot, "exchange", None) for bot in bots)]

    from src.trading.market_cycles import tablet_market

    def _fleet_markets() -> list:
        """Each bot's ``tablet_market``, read at each ask."""
        bots = list(bot_manager._bots.values())
        return [found for found in map(tablet_market, bots) if found is not None]

    get_keeper().hold_markets(_fleet_markets)

    _splash._on_finished_callback = catch_up_after_boot(
        _splash._on_finished_callback,
        bus,
        _start_all.TOPIC,
        _start_all.BEGIN,
        (_start_all.DONE, _start_all.CANCELLED),
        _trading_connectors,
    )

    log_manager.info("Application ready — main window displayed")
    result = app.exec()
    get_keeper().stop()
    bot_manager.stop_cycle_reader()

    log_manager.info("Saving state before shutdown...")
    bot_manager.save_all_state()
    try:
        instance_guard.release()
    except Exception as _lock_exc:  # noqa: BLE001
        log_manager.warning(f"Instance handle release raised: {_lock_exc}")
    loop.run_until_complete(bot_manager.stop_all())
    try:
        _drained = drain_pending_tasks(loop)
        if _drained:
            log_manager.info(
                "Cancelled %d still-pending asyncio tasks before loop.close()",
                _drained,
            )
    except Exception as _cancel_exc:  # noqa: BLE001
        log_manager.warning("pending-task drain at shutdown raised: %s", _cancel_exc)
    loop.close()
    log_manager.info("Application shutdown complete")

    return result


if __name__ == "__main__":
    _is_child = ("--child" in sys.argv) or (os.environ.get("ACERVATOR_CHILD") == "1")
    _no_watchdog = "--no-watchdog" in sys.argv
    _force_watchdog = "--watchdog" in sys.argv
    _is_frozen = getattr(sys, "frozen", False)

    if _is_child:
        if "--child" in sys.argv:
            sys.argv.remove("--child")
        sys.exit(main())
    elif _no_watchdog:
        sys.exit(main())
    elif _force_watchdog or _is_frozen:
        try:
            import acervator_watchdog as _wd

            sys.exit(_wd.run_self_watchdog(frozen=_is_frozen))
        except Exception as _exc:
            sys.stderr.write(f"watchdog failed ({_exc}); " f"running app directly.\n")
            sys.exit(main())
    else:
        sys.exit(main())
