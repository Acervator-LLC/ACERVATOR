"""The React History table, drawn inside ``QWebEngineView``.

``HistoryWebTable`` replaces the table widget ``HistoryTab`` used to hold.
``build_view_model`` returns only fields ``history_read_contract`` produced;
no cost, grade or colour is derived here. ``state_push_script`` embeds the
JSON as a bare JS expression and never wraps it in quotes.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from src.exchange import history_read_contract as hrc

try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    _HAS_WEBENGINE = True
except ImportError:
    # Without Qt, HistoryWebTable is never defined and the import site fails by name.
    _HAS_WEBENGINE = False

logger = logging.getLogger("acervator.gui.react_history")


#: The three files the page is built from. Order is load order.
ASSET_NAMES: tuple[str, ...] = (
    "vendor/react.production.min.js",
    "vendor/react-dom.production.min.js",
    "history_panel.js",
)

STYLE_ASSET = "history_panel.css"

#: The four modules a panel's ``styleOf`` is parsed by. Order is load order,
#: taken from ``desktop/renderer/index.html``. A page that leaves them out
#: paints no colour a Qt style sheet in its payload asked for.
STYLE_SOURCE_ASSETS: tuple[str, ...] = (
    "design_tokens.js",
    "theme_engine.js",
    "shared_widgets.js",
    "header_strip.js",
)

#: ``HistoryTab`` draws its own summary line, filter bar and pager.
TABLE_ONLY_CHROME = {"summary": False, "filters": False, "pager": False}

#: The JS expression that counts the rows the browser actually drew.
ROW_COUNT_JS = 'document.querySelectorAll("#panel-rows tr").length'


class HistoryPanelAssetMissing(RuntimeError):
    """An asset the page cannot be drawn without is not on disk."""


def asset_dir() -> Path:
    """The directory holding the panel's JS and CSS.

    ``__file__`` covers running from source; ``sys._MEIPASS`` covers the
    frozen build, which carries ``src/gui/web`` inside the bundle.
    """
    beside_module = Path(__file__).resolve().parent / "web"
    if beside_module.is_dir():
        return beside_module
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "src" / "gui" / "web"
    return beside_module


def read_asset(name: str) -> str:
    """Return one asset's text, or raise ``HistoryPanelAssetMissing``.

    ``newline=""`` keeps a CRLF checkout from reaching the page.
    """
    path = asset_dir() / name
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            return handle.read()
    except OSError as exc:
        raise HistoryPanelAssetMissing(
            f"History panel asset not readable: {path} ({type(exc).__name__})"
        ) from exc


def page_theme(theme: object = None) -> str:
    """The theme name a page opens in, always a name ``THEMES`` holds.

    A ``theme`` of None takes ``applied_theme``, which is the theme the
    application is painted in, so a page opens on the operator's choice.
    """
    from .theme_engine import applied_theme, stored_theme

    return stored_theme(applied_theme() if theme is None else theme)


def _palette(theme: object = None, tone: object = None) -> dict:
    """The six chrome colours ``page_theme`` selects out of ``CHART_THEMES``,
    the two grounds ``--bg`` and ``--btn-bg`` through ``toward_black`` at
    ``NIGREDO_FRACTION`` when ``tone`` is ``NIGREDO``."""
    from .theme_engine import NIGREDO, NIGREDO_FRACTION, toward_black
    from .tradingview_chart import CHART_THEMES

    colors = CHART_THEMES[page_theme(theme)]
    ground = colors["bg"]
    button = colors["btn_bg"]
    if tone == NIGREDO:
        ground = toward_black(ground, NIGREDO_FRACTION)
        button = toward_black(button, NIGREDO_FRACTION)
    return {
        "--bg": ground,
        "--text": colors["text"],
        "--grid": colors["grid"],
        "--border": colors["border"],
        "--accent": colors["accent"],
        "--btn-bg": button,
    }


def palette_script(theme: object = None, tone: object = None) -> str:
    """The one JS statement rewriting a drawn page's six chrome colours, in
    the ``tone`` ``_palette`` takes.

    ``repaint_pages`` runs it on a page already up, which keeps every drawn
    row and the scroll position that a fresh ``page_html`` would lose.
    """
    calls = "".join(
        "d.style.setProperty(%s,%s);" % (json.dumps(name), json.dumps(value))
        for name, value in _palette(theme, tone).items()
    )
    return "(function(){var d=document.documentElement;" + calls + "})();"


def repaint_pages(root: Any, theme: object = None) -> int:
    """Run ``palette_script`` on every ``QWebEngineView`` under ``root``, each
    in the tone its ``TONE_PROPERTY`` carries.

    Returns how many views took it, and 0 without WebEngine or without a
    ``root``.
    """
    if not _HAS_WEBENGINE or root is None:
        return 0
    from .theme_engine import TONE_PROPERTY

    painted = 0
    for view in root.findChildren(QWebEngineView):
        view.page().runJavaScript(palette_script(theme, view.property(TONE_PROPERTY)))
        painted += 1
    return painted


def page_html(
    style_assets: tuple,
    script_assets: tuple,
    body: str,
    theme: object = None,
    inline_scripts: tuple = (),
    tone: object = None,
) -> str:
    """One page as a string: styles, ``body``, the assets, then ``inline_scripts``.

    Each name in ``style_assets`` gets a ``<style data-asset>`` tag of its own,
    so a page can report which sheet it holds. ``parts`` is joined, never
    ``%``-formatted: the minified bundles named in ``ASSET_NAMES`` carry both
    ``%`` and braces.
    """
    overrides = "".join(f"{k}:{v};" for k, v in _palette(theme, tone).items())
    parts = [
        "<!DOCTYPE html>",
        '<html><head><meta charset="utf-8">',
    ]
    for name in style_assets:
        parts.append(f'<style data-asset="{name}">')
        parts.append(read_asset(name))
        parts.append("</style>")
    parts.extend(
        [
            "<style>:root{",
            overrides,
            "}</style></head><body>",
            body,
        ]
    )
    for name in script_assets:
        parts.append("<script>")
        parts.append(read_asset(name))
        parts.append("</script>")
    for source in inline_scripts:
        parts.append("<script>")
        parts.append(source)
        parts.append("</script>")
    parts.append("</body></html>")
    return "\n".join(parts)


def panel_html(theme: object = None) -> str:
    """The whole page as one string, with no network fetch."""
    return page_html((STYLE_ASSET,), ASSET_NAMES, '<div id="root"></div>', theme)


#: ``page_text_px`` reads text at this pixel size and scales it, so no hinting rounds it.
PAGE_TEXT_REFERENCE_PX = 1200

#: One ``QFontMetricsF`` per family list and weight ``page_text_metrics`` has built.
PAGE_TEXT_METRICS: dict = {}


def page_text_metrics(families: tuple, bold: bool) -> Any:
    """``QFontMetricsF`` of ``families`` at ``PAGE_TEXT_REFERENCE_PX``, bold when ``bold``."""
    key = (tuple(families), bool(bold))
    if key not in PAGE_TEXT_METRICS:
        from PySide6.QtGui import QFont, QFontMetricsF

        font = QFont()
        font.setFamilies(list(key[0]))
        font.setPixelSize(PAGE_TEXT_REFERENCE_PX)
        font.setBold(key[1])
        PAGE_TEXT_METRICS[key] = QFontMetricsF(font)
    return PAGE_TEXT_METRICS[key]


def page_text_px(text: str, families: tuple, size_px: float, bold: bool) -> float:
    """The width ``text`` draws at on a page, in ``families`` at ``size_px``."""
    metrics = page_text_metrics(families, bold)
    return metrics.horizontalAdvance(str(text)) * size_px / PAGE_TEXT_REFERENCE_PX


def screen_available_px(widget: Any) -> Optional[tuple]:
    """The width and height free on ``widget``'s screen, or None with no screen."""
    from PySide6.QtGui import QGuiApplication

    screen = widget.screen() or QGuiApplication.primaryScreen()
    if screen is None:
        return None
    size = screen.availableGeometry()
    return size.width(), size.height()


def _date_text(ts: int) -> str:
    """``ts`` as UTC ``YYYY-MM-DD HH:MM``; a ``ts`` of 0 gives ``(any)``."""
    if ts <= 0:
        return "(any)"
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def build_view_model(
    trades: list,
    filters: Any,
    page: int = 0,
    bot_manager: Any = None,
    last_fetched_ts: float = 0.0,
    now_ts: Optional[float] = None,
    filtered: Optional[list] = None,
    gate_index: Optional[dict] = None,
    voting_index: Optional[dict] = None,
    chrome: Optional[dict] = None,
    totals: Optional[hrc.SummaryTotals] = None,
    options: Optional[dict] = None,
    rendered: Optional[hrc.HistoryPage] = None,
) -> dict:
    """Everything the page draws, as one JSON-serialisable dict.

    A supplied ``filtered``, ``totals``, ``options`` and ``rendered`` page skip
    every pass over ``trades``, and ``gate_index`` and ``voting_index`` skip the
    log read.
    """
    retained = hrc.apply_filters(trades, filters) if filtered is None else filtered
    if rendered is None:
        rendered = hrc.build_page(retained, page, bot_manager, gate_index, voting_index)
    if totals is None:
        totals = hrc.summary_totals(retained)
    return {
        "columns": [
            {
                "index": c.index,
                "key": c.key,
                "header": c.header,
                "header_tooltip": c.header_tooltip,
            }
            for c in hrc.COLUMNS
        ],
        "page": rendered.as_dict(),
        "summary": hrc.summary_text(
            len(retained), len(trades), totals, last_fetched_ts, now_ts
        ),
        "filters": filters.as_dict(),
        "filter_options": hrc.filter_options(trades) if options is None else options,
        "loaded": len(trades),
        "from_text": _date_text(filters.from_ts),
        "to_text": _date_text(filters.to_ts),
        "chrome": dict(chrome) if chrome else {},
    }


def state_push_script(payload: dict) -> str:
    """The one JS statement pushed into the page.

    ``ensure_ascii=True`` escapes U+2028 and U+2029, which are legal inside a
    JSON string and are JavaScript line terminators.
    """
    return "window.acervatorSetState(" + json.dumps(payload, ensure_ascii=True) + ");"


if _HAS_WEBENGINE:

    class HistoryWebTable(QWidget):
        """The History table, hosted in ``QWebEngineView``.

        ``set_model`` pushes one view model, ``model`` returns the last one
        pushed, ``page_ready`` reports the document state, and ``row_count``
        counts the rows the DOM drew.
        """

        def __init__(self, parent=None, theme: object = None) -> None:
            super().__init__(parent)
            self.setAccessibleName("React History Table")
            self._last_model: dict = {}
            self._page_ready = False
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._web = QWebEngineView()
            self._web.loadFinished.connect(self._on_load_finished)
            self._web.setHtml(panel_html(theme))
            layout.addWidget(self._web, 1)

        @property
        def page_ready(self) -> bool:
            """True once ``_on_load_finished`` has seen a successful load."""
            return self._page_ready

        def model(self) -> dict:
            """A copy of ``_last_model``, empty before the first ``set_model``."""
            return dict(self._last_model)

        def set_model(self, model: dict) -> None:
            """Hold ``model`` in ``_last_model`` and push it when ``_page_ready``.

            ``_on_load_finished`` pushes a model handed over before the load.
            """
            self._last_model = model
            if self._page_ready:
                self._push(model)

        def row_count(self, callback: Callable[[Any], None]) -> bool:
            """Run ``ROW_COUNT_JS`` and hand the count to ``callback``.

            Returns False and calls nothing while ``_page_ready`` is False.
            """
            if not self._page_ready:
                return False
            self._web.page().runJavaScript(ROW_COUNT_JS, callback)
            return True

        def _push(self, model: dict) -> None:
            self._web.page().runJavaScript(state_push_script(model))

        def _on_load_finished(self, ok: bool) -> None:
            self._page_ready = bool(ok)
            if not ok:
                logger.warning("React History page failed to load")
                return
            if self._last_model:
                self._push(self._last_model)
