"""
# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
bot_wizard.py - Bot Creation Wizard
===================================
Feature split:
  Accumulation Bot: Target Balance, Scrumming Interval, TA Engine, Phantoms
  Extractor Bot: base-currency chunk, artillery sizing, compounding tier
  Both: Visibility
"""

from __future__ import annotations
import logging
from typing import Optional

from . import design_system as ds
from .color_alpha import coin_disc_color

logger = logging.getLogger("acervator.gui")

try:
    from PySide6.QtWidgets import (
        QWizard,
        QWizardPage,
        QVBoxLayout,
        QHBoxLayout,
        QFormLayout,
        QLabel,
        QComboBox,
        QSpinBox,
        QDoubleSpinBox,
        QCheckBox,
        QRadioButton,
        QGroupBox,
        QPushButton,
        QScrollArea,
        QWidget,
    )
    from PySide6.QtCore import Qt, QSize
    from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
    from .tooltips import set_description

    _HAS_QT = True
except ImportError:
    _HAS_QT = False
from src.core.asset_logos import LogoCache
from src.gui.qt_safe_events import safe_process_events
from src.exchange.lazy_singleton import ThrottledFault
from src.trading.container.config import (
    CEILING_MULTIPLE_MAX,
    CEILING_MULTIPLE_MIN,
    DETONATION_BAR_MAX,
    DETONATION_BAR_MIN,
    DETONATION_CONFIDENCE_MIN_DEFAULT,
    POSITION_CEILING_MULTIPLE_DEFAULT,
    BotConfig,
    as_finite_float,
)
from .descriptions import BOT_WIZARD_DESCRIPTIONS
from .main_tabs.bot_wizard_surface import (
    PHANTOM_CHECK_FORMAT,
    PHANTOM_SUPPORTED_TEXT,
    PHANTOM_TOOL_TIP_FORMAT,
    PHANTOM_UNKNOWN_EXCHANGE,
    PHANTOM_UNSUPPORTED_FORMAT,
    WALK_BACK,
    WALK_CANCEL,
    WALK_FINISH,
    WALK_NEXT,
    WALK_TOOLTIPS,
    info_tool_tip,
)

#: The volume a pair row sorts and labels by when `as_finite_float` refuses it.
VOLUME_REFUSED_USD: float = 0.0


def _market_text(value) -> str:
    """The text one market row carries, empty where it carries no text."""
    return value if type(value) is str else ""


def _show_stored_target(box, stored, page) -> bool:
    """Put the stored default target into ``box``, or draw the dash instead.

    ``as_box_figure`` is the admission, and a figure it refuses leaves ``box``
    at the bottom of its span showing ``REFUSED_FIGURE_TEXT``, names the key in
    the log, and clears the dash on the first move so ``page.isComplete`` turns
    true; the answer is whether the stored default was refused.
    """
    from src.gui.main_tabs.bot_wizard_surface import (
        REFUSED_FIGURE_LOG,
        REFUSED_FIGURE_TEXT,
    )
    from src.trading.container.config import as_box_figure

    read = as_box_figure(stored, box.minimum(), box.maximum())
    if read is not None:
        box.setValue(read)
        return False
    box.setSpecialValueText(REFUSED_FIGURE_TEXT)
    box.setValue(box.minimum())
    logger.warning(
        REFUSED_FIGURE_LOG, "default_target_balance", stored, REFUSED_FIGURE_TEXT
    )
    box.valueChanged.connect(lambda _v: _target_entered(box, page))
    return True


def _target_entered(box, page) -> None:
    """Take the dash off ``box`` and tell ``page`` its Finish button may light."""
    box.setSpecialValueText("")
    page.completeChanged.emit()


def _sub_sector_box(form, sector, on_change) -> Optional["QComboBox"]:
    """Add the Sub-sector row ``sub_sector_items`` fills for ``sector`` to ``form``, open on ``opening_sub_sector_index``."""
    from .main_tabs.bot_wizard_surface import (
        ROW_LABELS,
        SUB_SECTOR_COMBO,
        TOOL_TIPS,
        opening_sub_sector_index,
        sub_sector_items,
    )

    items = sub_sector_items(sector)
    if not items:
        return None
    box = QComboBox()
    for label, value in items:
        box.addItem(label, value)
    box.setCurrentIndex(opening_sub_sector_index(sector))
    box.currentIndexChanged.connect(on_change)
    set_description(box, TOOL_TIPS[SUB_SECTOR_COMBO])
    form.addRow(ROW_LABELS[SUB_SECTOR_COMBO], box)
    return box


def _picked_group(box) -> str:
    """The group ``box`` shows, empty for ``ALL_SUB_SECTORS_TEXT`` or no box."""
    return "" if box is None else str(box.currentData() or "")


def _base_labels(markets) -> list:
    """Every entry the Base Currency drop-down offers over ``markets``, through
    ``bot_wizard_surface.base_items_for``.

    One list serves this page and the surface the React page reads, so neither
    can offer a money leg the other does not.
    """
    from .main_tabs.bot_wizard_surface import base_items_for

    return [label for label, _value in base_items_for(markets)]


#: One reader over the logo library; ``resolve`` is never called, so a wizard row
#: draws the kept file or the lettered disc and never waits on a network read.
KEPT_LOGOS = LogoCache()

_ICON_LOAD_FAULT = ThrottledFault(
    "coin icon loading",
    "Assets whose logo cannot be read will show a lettered circle.",
)


def _get_coin_icon(symbol: str, size: int = 20) -> Optional["QIcon"]:
    """Get coin logo as QIcon — the logo library's kept file, or a generated fallback.

    Returns None when PySide6 is absent, because there is no QIcon type
    to build. All three callers already read the result as optional and
    fall back to a text-only row: AssetSelectionPage._filter_assets in
    this module, and update_bots in main_window's BotStatusTable and
    ExtractorBotTable. Each guards with `if icon:`. The annotation now
    says what the function does.

    KEPT_LOGOS.kept_path reads the library and fetches nothing, so creating
    a position never waits on a network read.
    """
    if not _HAS_QT:
        return None
    try:
        path = KEPT_LOGOS.kept_path(symbol)
        if path and path.exists():
            px = QPixmap(str(path))
            if not px.isNull():
                _ICON_LOAD_FAULT.note_success()
                return QIcon(
                    px.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
    except Exception as _icon_exc:  # noqa: BLE001 - GUI fallback path
        _ICON_LOAD_FAULT.note_failure(_icon_exc)
    px = QPixmap(size, size)
    px.fill(QColor(0, 0, 0, 0))
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(coin_disc_color(symbol)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(1, 1, size - 2, size - 2)
    p.setPen(QColor(255, 255, 255))
    p.setFont(QFont("Segoe UI", int(size * 0.45), QFont.Bold))
    from PySide6.QtCore import QRectF

    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, symbol[0])
    p.end()
    return QIcon(px)


def _markets_on_way(page, exchange_id) -> bool:
    """True while *page* waits for *exchange_id*'s market rows."""
    wait = page._market_waits.get(exchange_id)
    return wait is not None and wait.on_way


def _load_markets(page, exchange_id: str, doing: str) -> None:
    """Run ``page._fetch_markets`` off the window's thread; ``page._draw_markets`` draws the landed rows."""
    from .venue_wait import VenueWait

    def landed(rows) -> None:
        page._markets_cache[exchange_id] = rows
        _draw_landed(page, exchange_id)

    def failed(exc: BaseException) -> None:
        page._markets_cache[exchange_id] = []
        _draw_landed(page, exchange_id)
        if page._exchange.currentData() == exchange_id:
            page._status.setText(f"Failed to load markets: {str(exc)[:50]}")

    wait = VenueWait(
        page,
        exchange_id.capitalize(),
        doing,
        lambda: page._fetch_markets(exchange_id),
        landed,
        failed,
        page._status.setText,
    )
    page._market_waits[exchange_id] = wait
    wait.start()
    page.completeChanged.emit()


def _draw_landed(page, exchange_id: str) -> None:
    """Draw *exchange_id*'s rows on *page* while it is still chosen, and let Next weigh the page."""
    if page._exchange.currentData() == exchange_id:
        page._draw_markets(exchange_id)
    page.completeChanged.emit()


if _HAS_QT:

    PAGE_ASSET = 0
    PAGE_MODE = 1
    PAGE_PARAMS = 2
    PAGE_PHANTOM = 3
    PAGE_EXTRACTOR_POOL = 4

    class AssetSelectionPage(QWizardPage):
        def __init__(
            self, exchanges: list[dict], parent=None, sector: str = "", figures=None
        ):
            super().__init__(parent)
            self.setAccessibleName("Asset Selection Page")
            self.setTitle("Select Asset Pair")
            self.setSubTitle("Choose the exchange and trading pair.")
            self._exchanges = exchanges
            from .main_tabs.bot_wizard_surface import normalise_sector

            self._sector = normalise_sector(sector)
            self._figures = figures
            self._connectors = dict
            self._schedule = None
            self._price_waits: dict = {}
            self._target_rows: list = []
            self._target_labels: list = []
            form = QFormLayout(self)
            self._form = form

            self._sub_sector: Optional[QComboBox] = None
            self._sub_sector_wait = None
            self._build_sub_sector_row(form)

            self._exchange = QComboBox()
            for exch in exchanges:
                eid = _market_text(exch.get("exchange_id"))
                self._exchange.addItem(exch.get("display_name", eid), eid)
            self._exchange.currentIndexChanged.connect(self._on_exchange_changed)
            set_description(self._exchange, BOT_WIZARD_DESCRIPTIONS["exchange"])
            form.addRow("Exchange:", self._exchange)

            self._base = QComboBox()
            self._base.addItems(_base_labels([]))
            self._base.currentIndexChanged.connect(self._filter_assets)
            set_description(self._base, BOT_WIZARD_DESCRIPTIONS["base"])
            form.addRow("Base Currency:", self._base)

            target_row = QHBoxLayout()
            self._target = QComboBox()
            self._target.setMinimumWidth(400)
            self._target.setIconSize(QSize(20, 20))
            self._target.currentIndexChanged.connect(self._update_info)
            self._target.activated.connect(self._on_target_picked)
            set_description(self._target, BOT_WIZARD_DESCRIPTIONS["target"])
            target_row.addWidget(self._target, stretch=1)
            self._info_btn = QPushButton(" ℹ ")
            self._info_btn.setStyleSheet(
                f"color: {ds.FOLD_SOURCE_MANUAL}; font-weight: bold; "
                f"border: 1px solid {ds.FOLD_SOURCE_MANUAL}; "
                "border-radius: 10px; padding: 2px 6px; margin-left: 4px; "
                "max-width: 28px;"
            )
            self._info_btn.clicked.connect(self._show_info)
            target_row.addWidget(self._info_btn)
            form.addRow("Target Asset:", target_row)

            from .main_tabs.bot_wizard_surface import ROW_LABELS, VARIANT_ROW

            self._variant = QLabel("")
            self._variant.setWordWrap(True)
            self._variant.setObjectName(VARIANT_ROW)
            form.addRow(ROW_LABELS[VARIANT_ROW], self._variant)
            form.setRowVisible(self._variant, False)

            self._status = QLabel("")
            self._status.setWordWrap(True)
            form.addRow(self._status)
            self._markets_cache: dict = {}
            self._market_waits: dict = {}
            self._target_symbols: list = []
            self._target_reasons: list = []
            self._descriptions_cache: dict = {}
            try:
                from src.exchange.crypto_assets import ASSETS

                for sym, a in ASSETS.items():
                    parts = [a.description or a.name]
                    if a.consensus:
                        parts.append(f"Consensus: {a.consensus}")
                    if a.launch_year:
                        parts.append(f"Launched: {a.launch_year}")
                    if a.category:
                        parts.append(f"Category: {a.category}")
                    self._descriptions_cache[sym] = f"{a.name} ({sym})\n" + "\n".join(
                        parts
                    )
            except Exception as _desc_exc:  # noqa: BLE001 - asset cache best-effort
                logger.debug("asset description cache failed: %s", _desc_exc)
            if exchanges:
                self._on_exchange_changed()

        def _build_sub_sector_row(self, form) -> None:
            """Open ``form`` on ``_sub_sector_box``, then start ``read_sub_sectors`` while ``groups_unread`` holds."""
            from .main_tabs.class_filter_surface import groups_unread

            self._sub_sector = _sub_sector_box(form, self._sector, self._filter_assets)
            if self._sub_sector is not None and groups_unread(self._sector):
                self._read_sub_sectors()

        def _read_sub_sectors(self) -> None:
            """Run ``read_sub_sectors`` off the window's thread; ``_filter_assets`` draws again when it lands."""
            from .main_tabs.bot_wizard_surface import read_sub_sectors
            from .main_tabs.class_filter_surface import (
                GROUP_READ_DOING,
                GROUP_READ_FAILED_FORMAT,
                GROUP_READ_SOURCE,
            )
            from .venue_wait import VenueWait

            def failed(exc: BaseException) -> None:
                self._status.setText(
                    GROUP_READ_FAILED_FORMAT.format(kind=type(exc).__name__, reason=exc)
                )

            wait = VenueWait(
                self,
                GROUP_READ_SOURCE,
                GROUP_READ_DOING,
                lambda: read_sub_sectors(self._sector),
                lambda _filed: self._filter_assets(),
                failed,
                logger.debug,
            )
            self._sub_sector_wait = wait
            wait.start()

        def _picked_sub_sector(self) -> str:
            """The group ``_picked_group`` reads off the Sub-sector row."""
            return _picked_group(self._sub_sector)

        def _on_exchange_changed(self):
            eid = self._exchange.currentData()
            if not eid:
                return
            if _markets_on_way(self, eid):
                self._status.setText(self._market_waits[eid].on_way_line())
                return
            self._status.setText(f"Loading from {eid.capitalize()}...")
            self._status.repaint()
            safe_process_events("legacy processEvents site")
            if eid not in self._markets_cache:
                _load_markets(self, eid, f"Loading from {eid.capitalize()}")
                return
            self._draw_markets(eid)

        def _draw_markets(self, exchange_id) -> None:
            """Fill Base Currency and Target Asset from *exchange_id*'s cached rows."""
            self._refill_base(exchange_id)
            self._filter_assets()

        def isComplete(self) -> bool:
            """False while the chosen venue's market rows are on their way."""
            waiting = _markets_on_way(self, self._exchange.currentData())
            return super().isComplete() and not waiting

        def end_market_waits(self) -> None:
            """End every market load on its way, so a late answer draws nothing."""
            for wait in self._market_waits.values():
                wait.end()
            if self._sub_sector_wait is not None:
                self._sub_sector_wait.end()

        def _refill_base(self, exchange_id):
            """Refill the Base Currency drop-down from the venue's market rows,
            through ``_base_labels``, and open it on a leg those rows quote.

            ``bot_wizard_surface.opening_base_index`` keeps the entry already
            shown while the rows quote a market in it, so the entry survives a
            venue change and a sector quoting none of the declared legs draws a
            list rather than an empty Target Asset row.

            The signal is blocked across the refill, so ``_filter_assets`` runs
            once from ``_on_exchange_changed`` rather than once per entry.
            """
            from .main_tabs.bot_wizard_surface import opening_base_index

            rows = self._markets_cache.get(exchange_id, [])
            wanted = self._base.currentText()
            labels = _base_labels(rows)
            self._base.blockSignals(True)
            if labels != [self._base.itemText(at) for at in range(self._base.count())]:
                self._base.clear()
                self._base.addItems(labels)
            self._base.setCurrentIndex(opening_base_index(labels, rows, wanted))
            self._base.blockSignals(False)

        def _fetch_markets(self, exchange_id):
            """The market rows the market record holds for *exchange_id* under the
            pressed sector, read through ``recorded_market_rows``."""
            from .main_tabs.bot_wizard_surface import recorded_market_rows

            return recorded_market_rows(exchange_id, self._sector)

        def _filter_assets(self):
            from .main_tabs.bot_wizard_surface import (
                UNTRADEABLE_LABEL_FORMAT,
                asset_status_text,
                market_expires,
                market_name,
                market_reason,
                market_unit_rule,
                markets_in_sub_sector,
                no_pairs_reason,
                recorded_market_rules,
                recorded_venue_rows,
            )

            eid = self._exchange.currentData()
            base = self._base.currentText().strip().upper()
            markets = self._markets_cache.get(eid, [])
            picked = self._picked_sub_sector()
            self._target.clear()
            self._target_symbols = []
            self._target_reasons = []
            self._target_unit_rules = []
            self._target_prices = []
            self._target_expiries = []
            self._target_rules = []
            self._target_rows = []
            self._target_labels = []
            excess = self._bot_excess()
            filtered = markets_in_sub_sector(
                [
                    m
                    for m in markets
                    if m.get("quote") == base and _market_text(m.get("base"))
                ],
                self._sector,
                picked,
            )
            # Cached volume only, since a network fetch here blocks the GUI thread.
            filtered.sort(
                key=lambda m: as_finite_float(m.get("volume")) or VOLUME_REFUSED_USD,
                reverse=True,
            )
            recorded = recorded_venue_rows(eid, self._sector)
            for m in filtered:
                vol = as_finite_float(m.get("volume"))
                vol_s = ""
                if vol is not None:
                    vol_s = (
                        f"${vol/1e9:.1f}B"
                        if vol >= 1e9
                        else (
                            f"${vol/1e6:.1f}M"
                            if vol >= 1e6
                            else f"${vol/1e3:.0f}K" if vol >= 1e3 else ""
                        )
                    )
                parts = [f"Vol: {vol_s}"] if vol_s else []
                # Admitted before it is compared, so one market's unreadable
                # swing draws no volatility and costs no other market its row.
                swing = as_finite_float(m.get("volatility"))
                if swing is not None and swing > 0:
                    parts.append(f"Volat: {swing:.1f}%")
                named = _market_text(m.get("base"))
                label = market_name(m) + (f"  ({', '.join(parts)})" if parts else "")
                self._target_labels.append(label)
                self._target_rows.append(m)
                reason = market_reason(recorded, m, self._sector, eid, excess)
                if reason:
                    label = UNTRADEABLE_LABEL_FORMAT.format(label=label, reason=reason)
                self._target_symbols.append(_market_text(m.get("symbol")))
                self._target_reasons.append(reason)
                self._target_unit_rules.append(
                    market_unit_rule(recorded, m, self._sector, eid)
                )
                self._target_prices.append(as_finite_float(m.get("price")))
                self._target_expiries.append(market_expires(recorded, m))
                self._target_rules.append(recorded_market_rules(recorded, m))
                # The cached icon only, since a download here blocks the GUI thread.
                icon = _get_coin_icon(named)
                if icon:
                    self._target.addItem(icon, label, named)
                else:
                    self._target.addItem(label, named)
            if not filtered:
                absence = no_pairs_reason(markets, base, self._sector, eid, picked)
                self._target_labels.append(absence)
                self._target_rows.append({})
                self._target_symbols.append("")
                self._target_reasons.append("")
                self._target_unit_rules.append("")
                self._target_prices.append(None)
                self._target_expiries.append(False)
                self._target_rules.append(None)
                self._target.addItem(absence, "")
            self._status.setText(
                asset_status_text(filtered, self._target_reasons, base)
            )
            self._update_info()
            self.write_picked()

        def _bot_figures(self) -> tuple:
            """The Target Balance and Opposing Trade Interval ``figures`` answers, else ``VARIANT_FIGURE_DEFAULTS``."""
            from typing import cast

            from .main_tabs.bot_wizard_surface import VARIANT_FIGURE_DEFAULTS

            if callable(self._figures):
                return cast(tuple, self._figures())
            return VARIANT_FIGURE_DEFAULTS

        def _bot_excess(self) -> float:
            """``sizing.bot_scrum_excess_usd`` at the ``_bot_figures`` the bot is created with."""
            from src.trading.scrumming.sizing import bot_scrum_excess_usd

            return bot_scrum_excess_usd(*self._bot_figures())

        def set_exchange_source(self, connectors, schedule) -> None:
            """Take the getter of the window's held connections and the ``schedule`` ``picked_price`` asks through."""
            self._connectors = connectors
            self._schedule = schedule

        def _picked_row(self) -> dict:
            """The market row the target combo shows, empty with none."""
            at = self._target.currentIndex()
            held = self._target_rows
            row = held[at] if 0 <= at < len(held) else {}
            return row if isinstance(row, dict) else {}

        def write_picked(self) -> None:
            """Rewrite the shown entry, the status line and the variant row through ``rules_reason`` and ``variant_line``."""
            from .main_tabs.bot_wizard_surface import (
                MARKET_PRICE_KEY,
                UNTRADEABLE_LABEL_FORMAT,
                asset_status_text,
                row_rate,
                rules_reason,
                variant_line,
            )

            row = self._picked_row()
            if not _market_text(row.get("symbol")):
                self._variant.setText("")
                self._form.setRowVisible(self._variant, False)
                return
            at = self._target.currentIndex()
            eid = self._exchange.currentData()
            rules = self._target_rules[at]
            price = as_finite_float(row.get(MARKET_PRICE_KEY))
            reason = rules_reason(
                rules, price, self._sector, eid, self._bot_excess(), rate=row_rate(row)
            )
            label = self._target_labels[at]
            if reason:
                label = UNTRADEABLE_LABEL_FORMAT.format(label=label, reason=reason)
            self._target_reasons[at] = reason
            self._target_prices[at] = price
            self._target.setItemText(at, label)
            kept = [one for one in self._target_rows if _market_text(one.get("symbol"))]
            base = self._base.currentText()
            self._status.setText(asset_status_text(kept, self._target_reasons, base))
            balance, interval = self._bot_figures()
            line = variant_line(rules, row, self._sector, eid, balance, interval)
            self._variant.setText(line)
            self._form.setRowVisible(self._variant, bool(line))

        def _on_target_picked(self, _at: int) -> None:
            """Run ``read_picked`` for the entry the operator chose."""
            self.read_picked()

        def read_picked(self) -> None:
            """Run ``write_picked``, then ask ``picked_reads`` once for a shown row holding no price and no note."""
            from .main_tabs.bot_wizard_surface import (
                MARKET_PRICE_KEY,
                MARKET_PRICE_NOTE_KEY,
                PRICE_READ_DOING,
                picked_reads,
            )
            from .venue_wait import VenueWait

            self.write_picked()
            row = self._picked_row()
            symbol = _market_text(row.get("symbol"))
            if not symbol or MARKET_PRICE_KEY in row or MARKET_PRICE_NOTE_KEY in row:
                return
            held = self._price_waits.get(symbol)
            if held is not None and held.on_way:
                return
            eid = _market_text(self._exchange.currentData())
            connectors: dict = self._connectors()
            schedule = self._schedule
            wait = VenueWait(
                self,
                eid.capitalize(),
                PRICE_READ_DOING,
                lambda: picked_reads(eid, symbol, connectors, schedule),
                lambda answer: self._price_landed(row, answer),
                lambda exc: self._price_landed(row, {MARKET_PRICE_NOTE_KEY: str(exc)}),
                self._status.setText,
            )
            self._price_waits[symbol] = wait
            wait.start()

        def _price_landed(self, row: dict, answer: dict) -> None:
            """Keep the keys ``answer`` carries on ``row``, then run ``write_picked``."""
            row.update(answer)
            self.write_picked()

        def end_price_waits(self) -> None:
            """End every price read on its way, so a late answer draws nothing."""
            for wait in self._price_waits.values():
                wait.end()

        def target_symbol(self) -> str:
            """The recorded symbol of the market the target combo shows, empty
            while no market is picked.

            ``get_config`` carries it so ``BotConfig`` keeps the market the
            operator picked rather than rebuilding one from the two legs.
            """
            at = self._target.currentIndex()
            held = getattr(self, "_target_symbols", [])
            return held[at] if 0 <= at < len(held) else ""

        def target_reason(self) -> str:
            """Why no built bot variant trades the pair the target combo shows,
            empty while one does."""
            at = self._target.currentIndex()
            held = getattr(self, "_target_reasons", [])
            return held[at] if 0 <= at < len(held) else ""

        def target_unit_rule(self) -> str:
            """The unit rule the pair the target combo shows demands, empty
            while the venue published no step and the sector cites no row."""
            at = self._target.currentIndex()
            held = getattr(self, "_target_unit_rules", [])
            return held[at] if 0 <= at < len(held) else ""

        def target_price(self):
            """One unit's price for the pair the target combo shows, None where
            the list carries no price for it."""
            at = self._target.currentIndex()
            held = getattr(self, "_target_prices", [])
            return held[at] if 0 <= at < len(held) else None

        def target_expires(self) -> bool:
            """True while the recording holds an expiry epoch for the pair the
            target combo shows."""
            at = self._target.currentIndex()
            held = getattr(self, "_target_expiries", [])
            return bool(held[at]) if 0 <= at < len(held) else False

        def target_rules(self):
            """The recorded ``MarketRules`` of the pair the target combo shows, None with none."""
            at = self._target.currentIndex()
            held = getattr(self, "_target_rules", [])
            return held[at] if 0 <= at < len(held) else None

        def target_rate(self):
            """``row_rate`` of the market row the target combo shows."""
            from .main_tabs.bot_wizard_surface import row_rate

            return row_rate(self._picked_row())

        def _update_info(self):
            sym = self._target.currentData()
            desc = self._descriptions_cache.get(sym, "")
            set_description(self._info_btn, info_tool_tip(sym, desc))

        def _show_info(self):
            """Show asset description popup on (i) click."""
            sym = self._target.currentData()
            if not sym:
                return
            desc = self._descriptions_cache.get(sym, "")
            if not desc:
                desc = f"{sym}\nNo detailed description available for this asset."
            from PySide6.QtWidgets import QMessageBox

            msg = QMessageBox(self)
            msg.setWindowTitle(f"Asset Info — {sym}")
            msg.setText(desc)
            msg.setIcon(QMessageBox.Information)
            msg.exec()

        def get_config(self):
            return {
                "exchange_id": self._exchange.currentData(),
                "base_currency": self._base.currentText().strip().upper(),
                "target_asset": self._target.currentData() or "",
                "symbol": self.target_symbol(),
                "asset_class": self._sector,
                "sizing_mode": self.target_unit_rule(),
            }

    class ModeSelectionPage(QWizardPage):
        def __init__(self, parent=None, sector: str = ""):
            """The wizard's first page, offering the engines ``sector`` serves.

            The Scrumming row carries the sector's own variant name, read from
            ``bot_wizard_surface.mode_offer``, and the Extractor row shows on
            the sectors that surface names. A row the sector does not offer is
            hidden with its description, and a sector whose variant is unbuilt
            draws ``mode_refusal`` and completes no page.
            """
            super().__init__(parent)
            self.setAccessibleName("Mode Selection Page")
            from .main_tabs.bot_wizard_surface import (
                EXTRACTOR_MODE,
                SCRUMMING_MODE,
                mode_offer,
                mode_refusal,
                normalise_sector,
            )

            self.setTitle("Trading Mode")
            self.setSubTitle("Select the trading engine for this bot.")
            self._sector = normalise_sector(sector)
            self._offer = mode_offer(self._sector)
            scrum_text = self._offer[SCRUMMING_MODE]
            ext_text = self._offer[EXTRACTOR_MODE]
            layout = QVBoxLayout(self)
            self._scrumming = QRadioButton(scrum_text)
            set_description(self._scrumming, BOT_WIZARD_DESCRIPTIONS["scrumming"])
            self._scrumming.setChecked(bool(scrum_text))
            sd = QLabel(
                "The core trading engine. Uses 12-indicator TA voting to optimize "
                "scrum-fold cycles relative to a Target Balance. Supports multi-timeframe "
                "Phantom Bot coordination, Landing Strip detection, MR Inspector "
                "Boosted Fold, and Smart Wire cross-compounding."
            )
            sd.setWordWrap(True)
            sd.setProperty("muted", True)
            layout.addWidget(self._scrumming)
            layout.addWidget(sd)
            self._scrumming.setVisible(bool(scrum_text))
            sd.setVisible(bool(scrum_text))

            self._extractor = QRadioButton(ext_text)
            set_description(self._extractor, BOT_WIZARD_DESCRIPTIONS["extractor"])
            ed = QLabel(
                "Grows a base-currency pool by extracting volatility from "
                "top-N */<base> alt pairs. Fires small artillery rounds into "
                "bearish alt signals; closes on bullish signals only if the "
                "exit nets MORE base units than it started with (double-layer "
                "valuation). Multi-pair by design — no spawn cascades, no "
                "phantoms. Per-position Manual Fire in the bot's detail "
                "dialog (Positions Held tab)."
            )
            ed.setWordWrap(True)
            ed.setProperty("muted", True)
            layout.addWidget(self._extractor)
            layout.addWidget(ed)
            self._extractor.setVisible(bool(ext_text))
            ed.setVisible(bool(ext_text))
            self._extractor.setChecked(bool(ext_text) and not scrum_text)

            self._refusal = QLabel(mode_refusal(self._sector))
            self._refusal.setWordWrap(True)
            self._refusal.setObjectName("mode_refusal")
            layout.addWidget(self._refusal)
            self._refusal.setVisible(bool(self._refusal.text()))
            layout.addStretch()

        def is_grid(self):
            return False  # Grid Bot deprecated

        def variant(self) -> str:
            """The Scrumming variant this page offers, empty where it offers
            none. ``sizing.sector_variant`` names the same variant for the
            sector the built bot carries."""
            from .main_tabs.bot_wizard_surface import SCRUMMING_MODE

            return self._offer[SCRUMMING_MODE]

        def offers_an_engine(self) -> bool:
            """True while the page offers at least one engine for its sector."""
            return any(self._offer.values())

        def isComplete(self) -> bool:
            """False while the page offers no engine, so Next refuses a page
            carrying a refusal and no choice."""
            return self.offers_an_engine()

        def is_extractor(self) -> bool:
            """Return True when the operator selected the Extractor
            radio. Consumed by TradingParamsPage.set_mode() to swap
            the form's visible widgets, and by BotCreationWizard.nextId()
            + get_config() to route the wizard properly."""
            return self._extractor.isChecked()

    class ExtractorPoolPage(QWizardPage):
        # The asset the pool accumulates into. Alts trade against it.
        _POOL_BASES = ["BTC", "ETH", "USDT", "USDC", "BNB"]

        def __init__(self, exchanges: list[dict], parent=None) -> None:
            super().__init__(parent)
            self.setTitle("Extractor Pool")
            self.setSubTitle(
                "Choose the base currency the pool accumulates and "
                "select target alt pairs from the market record. "
                "Leave all unchecked to use auto-scan (top-N by volume)."
            )
            self._exchanges = exchanges
            self._markets_cache: dict = {}
            self._market_waits: dict = {}

            outer = QVBoxLayout(self)
            form = QFormLayout()

            self._exchange = QComboBox()
            for exch in exchanges:
                eid = _market_text(exch.get("exchange_id"))
                self._exchange.addItem(exch.get("display_name", eid), eid)
            self._exchange.currentIndexChanged.connect(self._on_exchange_changed)
            set_description(self._exchange, BOT_WIZARD_DESCRIPTIONS["pool_exchange"])
            form.addRow("Exchange:", self._exchange)

            self._base = QComboBox()
            self._base.addItems(self._POOL_BASES)
            self._base.currentIndexChanged.connect(self._refresh_alt_list)
            set_description(self._base, BOT_WIZARD_DESCRIPTIONS["pool_base"])
            form.addRow("Pool Base Currency:", self._base)
            outer.addLayout(form)

            self._status = QLabel("")
            self._status.setWordWrap(True)
            outer.addWidget(self._status)

            outer.addWidget(QLabel("Compatible alt pairs (auto-scanned):"))
            from PySide6.QtWidgets import QListWidget

            self._alt_list = QListWidget()
            self._alt_list.setSelectionMode(QListWidget.NoSelection)
            # 10-50 alt pairs typical.
            self._alt_list.setMinimumHeight(280)
            self._alt_list.setAccessibleName("Compatible alt pairs")
            set_description(self._alt_list, BOT_WIZARD_DESCRIPTIONS["alt_list"])
            outer.addWidget(self._alt_list)

            if exchanges:
                self._on_exchange_changed()

        def _on_exchange_changed(self) -> None:
            eid = self._exchange.currentData()
            if not eid:
                return
            if _markets_on_way(self, eid):
                self._status.setText(self._market_waits[eid].on_way_line())
                return
            self._status.setText(f"Loading {eid.capitalize()} markets...")
            self._status.repaint()
            safe_process_events("legacy processEvents site")
            if eid not in self._markets_cache:
                _load_markets(self, eid, f"Loading {eid.capitalize()} markets")
                return
            self._refresh_alt_list()

        def _draw_markets(self, exchange_id) -> None:
            """Refill the alt list from the chosen venue's cached rows."""
            del exchange_id
            self._refresh_alt_list()

        def isComplete(self) -> bool:
            """False while the chosen venue's market rows are on their way."""
            waiting = _markets_on_way(self, self._exchange.currentData())
            return super().isComplete() and not waiting

        def end_market_waits(self) -> None:
            """End every market load on its way, so a late answer draws nothing."""
            for wait in self._market_waits.values():
                wait.end()

        def _fetch_markets(self, exchange_id: str) -> list[dict]:
            """The crypto market rows the market record holds for
            *exchange_id*, read through ``recorded_market_rows``."""
            from .main_tabs.bot_wizard_surface import (
                SECTOR_DEFAULT,
                recorded_market_rows,
            )

            return recorded_market_rows(exchange_id, SECTOR_DEFAULT)

        def _refresh_alt_list(self) -> None:
            """Repopulate the list with all alts available
            against the currently-selected base."""
            from PySide6.QtWidgets import QListWidgetItem

            eid = self._exchange.currentData()
            base = self._base.currentText().strip().upper()
            markets = self._markets_cache.get(eid, [])
            self._alt_list.clear()
            filtered = [
                m
                for m in markets
                if m.get("quote") == base
                and _market_text(m.get("base"))
                and _market_text(m.get("symbol"))
            ]
            filtered.sort(
                key=lambda m: as_finite_float(m.get("volume")) or VOLUME_REFUSED_USD,
                reverse=True,
            )
            for m in filtered:
                vol = as_finite_float(m.get("volume"))
                if vol is None:
                    vol_s = ""
                elif vol >= 1e9:
                    vol_s = f"${vol/1e9:.1f}B"
                elif vol >= 1e6:
                    vol_s = f"${vol/1e6:.1f}M"
                elif vol >= 1e3:
                    vol_s = f"${vol/1e3:.0f}K"
                else:
                    vol_s = ""
                named = _market_text(m.get("base"))
                label = f"{named}  ({vol_s})" if vol_s else named
                item = QListWidgetItem(label)
                item.setData(Qt.UserRole, _market_text(m.get("symbol")))
                self._alt_list.addItem(item)
            self._status.setText(
                f"{len(filtered)} */{base} pairs available. The Extractor "
                f"auto-scans the top-N of them."
            )

        def get_config(self) -> dict:
            """Returns the wizard's extractor-pool selection.

            Output shape:
              exchange_id (str): selected exchange id
              base_currency (str): the pool's base (which asset is accumulated)
              target_asset (str): pool sigil, since the Extractor holds a
                pool of alts rather than one target asset.
            """
            base = self._base.currentText().strip().upper()
            return {
                "exchange_id": self._exchange.currentData(),
                "base_currency": base,
                "target_asset": "*",  # pool sigil — multi-pair indicator
            }

    class TradingParamsPage(QWizardPage):
        def __init__(self, defaults: dict, parent=None):
            super().__init__(parent)
            self.setTitle("Trading Parameters")
            self._is_grid = False
            self._details_boxes: dict = {}
            outer = QVBoxLayout(self)
            outer.setContentsMargins(0, 0, 0, 0)
            outer.setSpacing(0)
            self._scroll = QScrollArea(self)
            self._scroll.setWidgetResizable(True)
            self._scroll.setFrameShape(QScrollArea.NoFrame)
            self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            inner = QWidget()
            self._scroll.setWidget(inner)
            outer.addWidget(self._scroll)
            groups = QVBoxLayout(inner)
            groups.setContentsMargins(12, 12, 12, 12)
            groups.setSpacing(10)

            def _mkform():
                f = QFormLayout()
                f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
                f.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
                f.setHorizontalSpacing(18)
                f.setVerticalSpacing(8)
                return f

            self._mode_group = QGroupBox("Trading Parameters")
            mf = _mkform()
            self._mode_group.setLayout(mf)

            self._visibility = QComboBox()
            self._visibility.addItem("Order Book (Visible)", "orderbook")
            self._visibility.addItem("Internal (Invisible)", "internal")
            # defaults carries the stored bot_visibility; findData refuses a name
            # the two items do not offer, leaving the box on orderbook.
            _vis_at = self._visibility.findData(
                defaults.get("bot_visibility", "orderbook")
            )
            if _vis_at >= 0:
                self._visibility.setCurrentIndex(_vis_at)
            set_description(self._visibility, BOT_WIZARD_DESCRIPTIONS["visibility"])
            self._visibility.currentIndexChanged.connect(self._on_visibility_changed)
            mf.addRow("Order Visibility:", self._visibility)

            from ..trading.bot_container import STACK_MODE_DEFAULT

            self._stack_mode = QCheckBox(BOT_WIZARD_DESCRIPTIONS["stack_mode"])
            # One declaration, so the box and the config cannot disagree.
            self._stack_mode.setChecked(STACK_MODE_DEFAULT)
            set_description(self._stack_mode, BOT_WIZARD_DESCRIPTIONS["stack_mode"])
            mf.addRow(self._stack_mode)

            self._split_distance = QDoubleSpinBox()
            self._split_distance.setRange(0.1, 20.0)
            self._split_distance.setDecimals(2)
            self._split_distance.setSuffix(" %")
            self._split_distance.setValue(1.0)
            set_description(
                self._split_distance, BOT_WIZARD_DESCRIPTIONS["split_distance"]
            )
            mf.addRow("Split Distance:", self._split_distance)

            self._stack_count = QSpinBox()
            self._stack_count.setRange(2, 20)
            self._stack_count.setValue(3)
            set_description(self._stack_count, BOT_WIZARD_DESCRIPTIONS["stack_count"])
            mf.addRow("Tranche Count:", self._stack_count)

            from .main_tabs.bot_wizard_surface import (
                COMBO_FIELDS as _WIZARD_COMBOS,
            )

            self._stack_spacing = QComboBox()
            for _words, _mode in _WIZARD_COMBOS["stack_spacing"]:
                self._stack_spacing.addItem(_words, _mode)
            set_description(
                self._stack_spacing, BOT_WIZARD_DESCRIPTIONS["stack_spacing"]
            )
            mf.addRow("Spacing:", self._stack_spacing)

            groups.addWidget(self._mode_group)

            self._scrum_group = QGroupBox("Scrumming Settings")
            sf = _mkform()
            self._scrum_group.setLayout(sf)

            self._scrumming_interval = QDoubleSpinBox()
            self._scrumming_interval.setRange(0.1, 20.0)
            self._scrumming_interval.setDecimals(2)
            self._scrumming_interval.setSuffix(" %")
            self._scrumming_interval.setValue(1.0)
            set_description(
                self._scrumming_interval, BOT_WIZARD_DESCRIPTIONS["scrumming_interval"]
            )
            sf.addRow("Opposing Trade Interval:", self._scrumming_interval)

            self._bb_tolerance = QDoubleSpinBox()
            self._bb_tolerance.setRange(0.25, 5.0)
            self._bb_tolerance.setDecimals(2)
            self._bb_tolerance.setSuffix(" %")
            self._bb_tolerance.setValue(1.0)
            set_description(self._bb_tolerance, BOT_WIZARD_DESCRIPTIONS["bb_tolerance"])
            sf.addRow("BB Tolerance:", self._bb_tolerance)
            from .boost_box import BOOST_FIELDS, boost_box

            self._proximity_boost = boost_box(
                None, "proximity_boost_pct", BOT_WIZARD_DESCRIPTIONS["proximity_boost"]
            )
            sf.addRow(BOOST_FIELDS["proximity_boost_pct"][0], self._proximity_boost)

            self._ls_candles = QSpinBox()
            self._ls_candles.setRange(2, 10)
            self._ls_candles.setValue(3)
            self._ls_candles.setSuffix(" candles")
            set_description(self._ls_candles, BOT_WIZARD_DESCRIPTIONS["ls_candles"])
            sf.addRow("Landing Strip Candles:", self._ls_candles)
            self._landing_strip_boost = boost_box(
                None,
                "landing_strip_boost_pct",
                BOT_WIZARD_DESCRIPTIONS["landing_strip_boost"],
            )
            sf.addRow(
                BOOST_FIELDS["landing_strip_boost_pct"][0], self._landing_strip_boost
            )

            self._ta_timeframe = QComboBox()
            for _tf in ("1m", "5m", "15m", "30m", "1h", "4h", "1d"):
                self._ta_timeframe.addItem(_tf, _tf)
            self._ta_timeframe.setCurrentIndex(4)  # Default 1h
            set_description(self._ta_timeframe, BOT_WIZARD_DESCRIPTIONS["ta_timeframe"])
            sf.addRow("TA Timeframe:", self._ta_timeframe)
            self._ta_tf_form = sf
            self._ta_tf_notice = QLabel("")
            self._ta_tf_notice.setWordWrap(True)
            self._ta_tf_notice.setStyleSheet(f"color: {ds.WARNING}; font-size: 11px;")
            sf.addRow(self._ta_tf_notice)
            sf.setRowVisible(self._ta_tf_notice, False)

            self._target_balance = QDoubleSpinBox()
            self._target_balance.setRange(1.0, 1000000.0)
            self._target_balance.setDecimals(2)
            self._target_balance.setPrefix("$ ")
            self._target_balance.setValue(200.0)
            self._target_refused = _show_stored_target(
                self._target_balance,
                defaults.get("default_target_balance", 200.0),
                self,
            )
            set_description(
                self._target_balance, BOT_WIZARD_DESCRIPTIONS["target_balance"]
            )
            sf.addRow("Target Balance:", self._target_balance)

            self._max_entry_px = QDoubleSpinBox()
            self._max_entry_px.setRange(0.0, 10_000_000.0)
            self._max_entry_px.setDecimals(8)
            self._max_entry_px.setPrefix("$ ")
            self._max_entry_px.setValue(0.0)
            set_description(self._max_entry_px, BOT_WIZARD_DESCRIPTIONS["max_entry_px"])
            sf.addRow("Max Entry Price:", self._max_entry_px)

            self._min_entry_px = QDoubleSpinBox()
            self._min_entry_px.setRange(0.0, 10_000_000.0)
            self._min_entry_px.setDecimals(8)
            self._min_entry_px.setPrefix("$ ")
            self._min_entry_px.setValue(0.0)
            set_description(self._min_entry_px, BOT_WIZARD_DESCRIPTIONS["min_entry_px"])
            sf.addRow("Min Entry Price:", self._min_entry_px)

            self._trading_fee = self._fee_box()
            sf.addRow("Trading Fee %:", self._trading_fee)

            self._max_target_growth_pct = QDoubleSpinBox()
            self._max_target_growth_pct.setRange(0.0, 100.0)
            self._max_target_growth_pct.setSuffix(" %")
            self._max_target_growth_pct.setDecimals(2)
            self._max_target_growth_pct.setSingleStep(0.25)
            self._max_target_growth_pct.setValue(1.0)
            set_description(
                self._max_target_growth_pct,
                BOT_WIZARD_DESCRIPTIONS["max_target_growth_pct"],
            )
            sf.addRow("Max Target Growth %:", self._max_target_growth_pct)
            sf.addRow(self._details_box("profit_folding_active"))

            from .main_tabs.bot_wizard_surface import UNIT_NOTES

            self._unit_rule = ""
            self._unit_price = None
            self._unit_notes: dict = {}
            for _note in UNIT_NOTES:
                _line = QLabel("")
                _line.setWordWrap(True)
                _line.setObjectName(_note)
                _line.setAccessibleName(_note)
                _line.setVisible(False)
                self._unit_notes[_note] = _line
                sf.addRow(_line)
            self._scrumming_interval.valueChanged.connect(self._write_unit_notes)
            self._target_balance.valueChanged.connect(self._write_unit_notes)

            groups.addWidget(self._scrum_group)

            self._adv_group = QGroupBox("Advanced Scrumming")
            af = _mkform()
            self._adv_group.setLayout(af)

            from .read_timeframe_combo import fill_read_combo

            self._exchange_id = ""
            self._scrum_read_tf = QComboBox()
            fill_read_combo(
                self._scrum_read_tf,
                self._exchange_id,
                str(self._ta_timeframe.currentData() or ""),
                "",
            )
            set_description(
                self._scrum_read_tf, BOT_WIZARD_DESCRIPTIONS["scrum_read_timeframe"]
            )
            self._ta_timeframe.currentIndexChanged.connect(
                lambda _at: fill_read_combo(
                    self._scrum_read_tf,
                    self._exchange_id,
                    str(self._ta_timeframe.currentData() or ""),
                    str(self._scrum_read_tf.currentData() or ""),
                )
            )
            af.addRow("Read Rate:", self._scrum_read_tf)

            self._band_travel_pct = QSpinBox()
            self._band_travel_pct.setRange(0, 100)
            self._band_travel_pct.setSuffix(" %")
            self._band_travel_pct.setValue(70)
            set_description(
                self._band_travel_pct, BOT_WIZARD_DESCRIPTIONS["band_travel_pct"]
            )
            af.addRow("Band Travel:", self._band_travel_pct)
            from .main_tabs.bot_wizard_surface import ROW_LABELS as _WIZARD_LABELS

            af.addRow(
                _WIZARD_LABELS["tranche_despawn_days"],
                self._details_box("tranche_despawn_days"),
            )

            groups.addWidget(self._adv_group)

            self._hedge_group = QGroupBox("Hedge Rebalance")
            hf = _mkform()
            self._hedge_group.setLayout(hf)

            self._hedge_rebalance = QCheckBox("Hedge Rebalance Active")
            self._hedge_rebalance.setChecked(True)
            set_description(
                self._hedge_rebalance, BOT_WIZARD_DESCRIPTIONS["hedge_rebalance"]
            )
            hf.addRow(self._hedge_rebalance)

            self._hedge_amount = QDoubleSpinBox()
            self._hedge_amount.setRange(0.0, 999999999.0)
            self._hedge_amount.setDecimals(2)
            self._hedge_amount.setPrefix("$ ")
            self._hedge_amount.setValue(BotConfig.hedge_balance)
            set_description(self._hedge_amount, BOT_WIZARD_DESCRIPTIONS["hedge_amount"])
            hf.addRow("Hedge Balance:", self._hedge_amount)

            groups.addWidget(self._hedge_group)

            self._cb_group = QGroupBox("Circuit Breakers")
            cf = _mkform()
            self._cb_group.setLayout(cf)

            self._cb_soft_pct = QDoubleSpinBox()
            self._cb_soft_pct.setRange(0.0, 100.0)
            self._cb_soft_pct.setDecimals(1)
            self._cb_soft_pct.setSuffix(" %")
            self._cb_soft_pct.setValue(25.0)
            set_description(self._cb_soft_pct, BOT_WIZARD_DESCRIPTIONS["cb_soft_pct"])
            cf.addRow("Soft CB Threshold:", self._cb_soft_pct)

            self._cb_hard_pct = QDoubleSpinBox()
            self._cb_hard_pct.setRange(0.0, 100.0)
            self._cb_hard_pct.setDecimals(1)
            self._cb_hard_pct.setSuffix(" %")
            self._cb_hard_pct.setValue(35.0)
            set_description(self._cb_hard_pct, BOT_WIZARD_DESCRIPTIONS["cb_hard_pct"])
            cf.addRow("Hard CB Threshold:", self._cb_hard_pct)

            self._cb_cooldown = QSpinBox()
            self._cb_cooldown.setRange(1, 100)
            self._cb_cooldown.setValue(3)
            set_description(self._cb_cooldown, BOT_WIZARD_DESCRIPTIONS["cb_cooldown"])
            cf.addRow("Soft CB Cooldown:", self._cb_cooldown)

            self._max_cartridge_pct = QDoubleSpinBox()
            self._max_cartridge_pct.setRange(0.0, 200.0)
            self._max_cartridge_pct.setDecimals(1)
            self._max_cartridge_pct.setSuffix(" %")
            self._max_cartridge_pct.setValue(10.0)
            set_description(
                self._max_cartridge_pct, BOT_WIZARD_DESCRIPTIONS["max_cartridge_pct"]
            )
            cf.addRow("Max Cartridge Size:", self._max_cartridge_pct)
            self._cartridge_boost = boost_box(
                None, "cartridge_boost_pct", BOT_WIZARD_DESCRIPTIONS["cartridge_boost"]
            )
            cf.addRow(BOOST_FIELDS["cartridge_boost_pct"][0], self._cartridge_boost)

            from ..trading.container.config import MAX_CARTRIDGE_SMART_DEFAULT

            self._cartridge_smart_chk = QCheckBox("Calibrate to BB range")
            self._cartridge_smart_chk.setChecked(MAX_CARTRIDGE_SMART_DEFAULT)
            set_description(
                self._cartridge_smart_chk,
                BOT_WIZARD_DESCRIPTIONS["cartridge_smart_chk"],
            )
            cf.addRow("Smart Cartridge:", self._cartridge_smart_chk)

            self._cartridge_smart_ceiling = QDoubleSpinBox()
            self._cartridge_smart_ceiling.setRange(1.0, 100.0)
            self._cartridge_smart_ceiling.setDecimals(1)
            self._cartridge_smart_ceiling.setSuffix(" %")
            self._cartridge_smart_ceiling.setValue(30.0)
            set_description(
                self._cartridge_smart_ceiling,
                BOT_WIZARD_DESCRIPTIONS["cartridge_smart_ceiling"],
            )
            cf.addRow("Smart Ceiling:", self._cartridge_smart_ceiling)

            groups.addWidget(self._cb_group)

            self._risk_group = QGroupBox("Risk Controls")
            rf = _mkform()
            self._risk_group.setLayout(rf)

            self._position_ceiling_enabled = QCheckBox("Enable Position Ceiling")
            self._position_ceiling_enabled.setChecked(False)
            set_description(
                self._position_ceiling_enabled,
                BOT_WIZARD_DESCRIPTIONS["position_ceiling_enabled"],
            )
            rf.addRow(self._position_ceiling_enabled)

            self._position_ceiling_multiple = QDoubleSpinBox()
            self._position_ceiling_multiple.setRange(
                CEILING_MULTIPLE_MIN, CEILING_MULTIPLE_MAX
            )
            self._position_ceiling_multiple.setDecimals(1)
            self._position_ceiling_multiple.setSingleStep(0.5)
            self._position_ceiling_multiple.setSuffix("x anchor")
            self._position_ceiling_multiple.setValue(POSITION_CEILING_MULTIPLE_DEFAULT)
            set_description(
                self._position_ceiling_multiple,
                BOT_WIZARD_DESCRIPTIONS["position_ceiling_multiple"],
            )
            rf.addRow("Ceiling Multiple:", self._position_ceiling_multiple)

            self._detonation_enabled = QCheckBox(
                "Enable Detonation (auto-harvest on bullish TF)"
            )
            self._detonation_enabled.setChecked(False)
            set_description(
                self._detonation_enabled, BOT_WIZARD_DESCRIPTIONS["detonation_enabled"]
            )
            rf.addRow(self._detonation_enabled)

            self._detonation_timeframe = QComboBox()
            self._detonation_timeframe.addItem("1d", "1d")
            self._detonation_timeframe.addItem("1w", "1w")
            set_description(
                self._detonation_timeframe,
                BOT_WIZARD_DESCRIPTIONS["detonation_timeframe"],
            )
            rf.addRow("Detonation TF:", self._detonation_timeframe)

            self._detonation_confidence_min = QDoubleSpinBox()
            self._detonation_confidence_min.setRange(
                DETONATION_BAR_MIN, DETONATION_BAR_MAX
            )
            self._detonation_confidence_min.setDecimals(2)
            self._detonation_confidence_min.setSingleStep(0.05)
            self._detonation_confidence_min.setValue(DETONATION_CONFIDENCE_MIN_DEFAULT)
            set_description(
                self._detonation_confidence_min,
                BOT_WIZARD_DESCRIPTIONS["detonation_confidence_min"],
            )
            rf.addRow("Min Confidence:", self._detonation_confidence_min)

            groups.addWidget(self._risk_group)

            # Conservative = every gate ON (default), Lean = every gate OFF.
            # 39 sims x 2 profiles measured ~94.9 % win rate for both.
            self._gates_group = QGroupBox("Strategy Gate Flags")
            gf = _mkform()
            self._gates_group.setLayout(gf)

            self._gate_scrum_ta_chk = QCheckBox("SCRUM requires bullish TA")
            self._gate_scrum_ta_chk.setChecked(True)
            set_description(
                self._gate_scrum_ta_chk, BOT_WIZARD_DESCRIPTIONS["gate_scrum_ta_chk"]
            )
            gf.addRow(self._gate_scrum_ta_chk)

            self._gate_scrum_uptrend_chk = QCheckBox("SCRUM holds in sustained uptrend")
            self._gate_scrum_uptrend_chk.setChecked(True)
            set_description(
                self._gate_scrum_uptrend_chk,
                BOT_WIZARD_DESCRIPTIONS["gate_scrum_uptrend_chk"],
            )
            gf.addRow(self._gate_scrum_uptrend_chk)

            self._gate_scrum_htf_chk = QCheckBox("SCRUM defers to higher-TF bullish")
            self._gate_scrum_htf_chk.setChecked(True)
            set_description(
                self._gate_scrum_htf_chk, BOT_WIZARD_DESCRIPTIONS["gate_scrum_htf_chk"]
            )
            gf.addRow(self._gate_scrum_htf_chk)

            self._gate_fold_ta_chk = QCheckBox("FOLD requires bearish TA")
            self._gate_fold_ta_chk.setChecked(True)
            set_description(
                self._gate_fold_ta_chk, BOT_WIZARD_DESCRIPTIONS["gate_fold_ta_chk"]
            )
            gf.addRow(self._gate_fold_ta_chk)

            self._gate_fold_htf_chk = QCheckBox("FOLD defers to higher-TF bearish")
            self._gate_fold_htf_chk.setChecked(True)
            set_description(
                self._gate_fold_htf_chk, BOT_WIZARD_DESCRIPTIONS["gate_fold_htf_chk"]
            )
            gf.addRow(self._gate_fold_htf_chk)
            gf.addRow(self._details_box("hunger_enabled"))
            gf.addRow(_WIZARD_LABELS["hunger_pace"], self._details_box("hunger_pace"))
            gf.addRow(self._details_box("shadow_enabled"))

            groups.addWidget(self._gates_group)

            from .main_tabs.bot_wizard_surface import (
                GROUP_TITLES as _WIZARD_GROUP_TITLES,
            )
            from .main_tabs.bot_wizard_surface import (
                NUMBER_FIELDS as _WIZARD_NUMBERS,
            )
            from .main_tabs.bot_wizard_surface import (
                TOOL_TIPS as _WIZARD_TIPS,
            )

            # set_market shows this only for a market the venue publishes a
            # whole-unit step for.
            self._whole_unit_group = QGroupBox(_WIZARD_GROUP_TITLES["whole_unit_group"])
            self._whole_unit_group.setVisible(False)
            uf = _mkform()
            self._whole_unit_group.setLayout(uf)

            self._whole_unit_open_units = self._spec_box(
                _WIZARD_NUMBERS["whole_unit_open_units"]
            )
            set_description(
                self._whole_unit_open_units, _WIZARD_TIPS["whole_unit_open_units"]
            )
            uf.addRow(
                _WIZARD_LABELS["whole_unit_open_units"], self._whole_unit_open_units
            )

            groups.addWidget(self._whole_unit_group)

            # set_market shows this only for a market the venue expires on a date.
            self._expiry_group = QGroupBox(_WIZARD_GROUP_TITLES["expiry_group"])
            self._expiry_group.setVisible(False)
            xf = _mkform()
            self._expiry_group.setLayout(xf)

            self._expiry_close = QComboBox()
            for _label, _code in _WIZARD_COMBOS["expiry_close"]:
                self._expiry_close.addItem(_label, _code)
            set_description(self._expiry_close, _WIZARD_TIPS["expiry_close"])
            xf.addRow("Expiry Close:", self._expiry_close)

            self._expiry_lead_mode = QComboBox()
            for _label, _code in _WIZARD_COMBOS["expiry_lead_mode"]:
                self._expiry_lead_mode.addItem(_label, _code)
            set_description(self._expiry_lead_mode, _WIZARD_TIPS["expiry_lead_mode"])
            xf.addRow("Expiry Lead Mode:", self._expiry_lead_mode)

            self._expiry_lead_fraction = QDoubleSpinBox()
            self._expiry_lead_fraction.setRange(0.00, 1.00)
            self._expiry_lead_fraction.setDecimals(2)
            self._expiry_lead_fraction.setSingleStep(0.05)
            self._expiry_lead_fraction.setValue(0.20)
            set_description(
                self._expiry_lead_fraction, _WIZARD_TIPS["expiry_lead_fraction"]
            )
            xf.addRow("Lead Fraction:", self._expiry_lead_fraction)

            self._expiry_lead_days = QDoubleSpinBox()
            self._expiry_lead_days.setRange(0.0, 36500.0)
            self._expiry_lead_days.setDecimals(1)
            self._expiry_lead_days.setSingleStep(1.0)
            self._expiry_lead_days.setSuffix(" days")
            self._expiry_lead_days.setValue(11.0)
            set_description(self._expiry_lead_days, _WIZARD_TIPS["expiry_lead_days"])
            xf.addRow("Lead Days:", self._expiry_lead_days)

            self._expiry_horizon = QDoubleSpinBox()
            self._expiry_horizon.setRange(0.0, 36500.0)
            self._expiry_horizon.setDecimals(1)
            self._expiry_horizon.setSingleStep(30.0)
            self._expiry_horizon.setSuffix(" days")
            self._expiry_horizon.setValue(365.0)
            set_description(self._expiry_horizon, _WIZARD_TIPS["expiry_horizon"])
            xf.addRow("Expiry Horizon:", self._expiry_horizon)

            groups.addWidget(self._expiry_group)

            # One group, so every Extractor widget shows and hides together.
            self._extractor_group = QGroupBox("Extractor — Pool && Artillery")
            self._extractor_group.setVisible(False)
            eform = QFormLayout(self._extractor_group)
            eform.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
            eform.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)

            self._ext_trading_fee = self._fee_box()
            eform.addRow("Trading Fee %:", self._ext_trading_fee)

            self._ext_chunk_size_usd = QDoubleSpinBox()
            self._ext_chunk_size_usd.setRange(10.0, 10_000_000.0)
            self._ext_chunk_size_usd.setPrefix("$")
            self._ext_chunk_size_usd.setDecimals(2)
            self._ext_chunk_size_usd.setValue(100.0)
            set_description(
                self._ext_chunk_size_usd, BOT_WIZARD_DESCRIPTIONS["ext_chunk_size_usd"]
            )
            eform.addRow("Chunk size (USD):", self._ext_chunk_size_usd)

            self._ext_artillery_size_usd = QDoubleSpinBox()
            self._ext_artillery_size_usd.setRange(0.5, 100_000.0)
            self._ext_artillery_size_usd.setPrefix("$")
            self._ext_artillery_size_usd.setDecimals(2)
            self._ext_artillery_size_usd.setValue(5.0)
            set_description(
                self._ext_artillery_size_usd,
                BOT_WIZARD_DESCRIPTIONS["ext_artillery_size_usd"],
            )
            eform.addRow("Artillery size (USD):", self._ext_artillery_size_usd)

            self._ext_scan_top_n = QSpinBox()
            self._ext_scan_top_n.setRange(5, 10)
            self._ext_scan_top_n.setValue(8)
            set_description(
                self._ext_scan_top_n, BOT_WIZARD_DESCRIPTIONS["ext_scan_top_n"]
            )
            eform.addRow("Watch list top-N:", self._ext_scan_top_n)

            self._ext_scan_refresh = QSpinBox()
            self._ext_scan_refresh.setRange(10, 240)
            self._ext_scan_refresh.setValue(60)
            self._ext_scan_refresh.setSuffix(" candles")
            set_description(
                self._ext_scan_refresh, BOT_WIZARD_DESCRIPTIONS["ext_scan_refresh"]
            )
            eform.addRow("Watch list refresh:", self._ext_scan_refresh)

            self._ext_exit_pct = QDoubleSpinBox()
            self._ext_exit_pct.setRange(10.0, 100.0)
            self._ext_exit_pct.setSuffix("%")
            self._ext_exit_pct.setDecimals(1)
            self._ext_exit_pct.setValue(100.0)
            set_description(self._ext_exit_pct, BOT_WIZARD_DESCRIPTIONS["ext_exit_pct"])
            eform.addRow("Exit %:", self._ext_exit_pct)

            groups.addWidget(self._extractor_group)

        def _on_visibility_changed(self):
            """Update UI elements when visibility mode changes."""

        @staticmethod
        def _spec_box(spec: dict):
            """A QSpinBox or QDoubleSpinBox holding the span, decimals, step,
            prefix, suffix, lowest-value words and value ``spec`` declares."""
            from .main_tabs.bot_wizard_surface import SPECIAL_VALUE_KEY, SPIN_INT

            box = QSpinBox() if spec["kind"] == SPIN_INT else QDoubleSpinBox()
            if "decimals" in spec:
                box.setDecimals(spec["decimals"])
            box.setRange(spec["minimum"], spec["maximum"])
            if "step" in spec:
                box.setSingleStep(spec["step"])
            if "prefix" in spec:
                box.setPrefix(spec["prefix"])
            if "suffix" in spec:
                box.setSuffix(spec["suffix"])
            if SPECIAL_VALUE_KEY in spec:
                box.setSpecialValueText(spec[SPECIAL_VALUE_KEY])
            box.setValue(spec["value"])
            return box

        def _details_box(self, name: str):
            """The box ``DETAILS_CHECK_FIELDS`` or ``DETAILS_NUMBER_FIELDS`` declares
            for ``name``, kept in ``_details_boxes``."""
            from .main_tabs.bot_wizard_surface import (
                CHECK_TEXTS,
                DETAILS_CHECK_FIELDS,
                DETAILS_NUMBER_FIELDS,
                TOOL_TIPS,
            )

            if name in DETAILS_CHECK_FIELDS:
                box = QCheckBox(CHECK_TEXTS[name])
                box.setChecked(DETAILS_CHECK_FIELDS[name])
            else:
                box = self._spec_box(DETAILS_NUMBER_FIELDS[name])
            set_description(box, TOOL_TIPS[name])
            self._details_boxes[name] = box
            return box

        def set_exchange_id(self, exchange_id: str | None) -> None:
            """Fill the TA Timeframe combo with ``available_timeframes`` of ``exchange_id``, or the current one, greyed, where it serves none."""
            try:
                from src.exchange.timeframes import (
                    available_timeframes,
                    unserved_timeframe_notice,
                )
            except Exception:
                return
            allowed = available_timeframes(exchange_id)
            current = self._ta_timeframe.currentData() or "1h"
            self._ta_timeframe.blockSignals(True)
            self._ta_timeframe.clear()
            for tf in allowed or (current,):
                self._ta_timeframe.addItem(tf, tf)
            self._ta_timeframe.setEnabled(bool(allowed))
            idx = self._ta_timeframe.findData(current)
            if idx < 0:
                idx = self._ta_timeframe.findData("1h")
            if idx < 0:
                idx = 0
            self._ta_timeframe.setCurrentIndex(idx)
            self._ta_timeframe.blockSignals(False)
            notice = unserved_timeframe_notice(
                exchange_id, current, self._ta_timeframe.currentData() or ""
            )
            self._ta_tf_notice.setText(notice)
            self._ta_tf_form.setRowVisible(self._ta_tf_notice, bool(notice))
            self._exchange_id = str(exchange_id or "")
            from .read_timeframe_combo import fill_read_combo

            fill_read_combo(
                self._scrum_read_tf,
                self._exchange_id,
                str(self._ta_timeframe.currentData() or ""),
                str(self._scrum_read_tf.currentData() or ""),
            )

        def set_market(
            self,
            unit_rule: str | None,
            price=None,
            picked: bool = True,
            expires: bool = False,
            rules=None,
            sector: str = "",
            *,
            rate,
        ) -> None:
            """Hold the picked market's rule, price, rate, expiry, rules and sector, then rewrite the unit lines and groups."""
            self._unit_rule = unit_rule or ""
            self._unit_price = price
            self._unit_rate = rate
            self._unit_market_picked = bool(picked)
            self._unit_rules = rules
            self._unit_sector = sector
            self._market_expires = bool(expires) and bool(picked)
            self._expiry_group.setVisible(self._market_expires)
            self._write_unit_notes()

        def _write_unit_notes(self) -> None:
            """Rewrite each unit line and gate the Whole-Unit group."""
            from .main_tabs.bot_wizard_surface import (
                picked_variant,
                row_rate,
                unit_notes,
                whole_unit_offered,
            )

            picked = getattr(self, "_unit_market_picked", False)
            whole = picked and whole_unit_offered(
                picked_variant(
                    getattr(self, "_unit_rules", None),
                    getattr(self, "_unit_sector", ""),
                    getattr(self, "_unit_price", None),
                    self._target_balance.value(),
                    self._scrumming_interval.value(),
                    getattr(self, "_unit_rate", None) or row_rate({}),
                )
            )
            self._market_whole_unit = whole
            self._whole_unit_group.setVisible(whole)
            held = unit_notes(
                getattr(self, "_unit_rule", ""),
                getattr(self, "_unit_price", None),
                self._target_balance.value(),
                self._scrumming_interval.value(),
                getattr(self, "_unit_market_picked", True),
                whole,
            )
            for name, line in self._unit_notes.items():
                text = held.get(name, "")
                line.setText(text)
                line.setVisible(bool(text))

        def unit_note_text(self, name: str) -> str:
            """The text one unit line draws, empty for a line with no text and
            for a name the page holds no line for."""
            line = self._unit_notes.get(name)
            return line.text() if line is not None else ""

        def _fee_box(self) -> QDoubleSpinBox:
            """A Trading Fee box: 0 to 5 % in 0.05 steps, opening at 0.6."""
            box = QDoubleSpinBox()
            box.setRange(0.0, 5.0)
            box.setSuffix(" %")
            box.setDecimals(2)
            box.setSingleStep(0.05)
            box.setValue(0.6)
            set_description(box, BOT_WIZARD_DESCRIPTIONS["trading_fee"])
            return box

        def set_mode(self, is_grid: bool, is_extractor: bool = False):
            """Show the seven Scrumming groups, the Extractor group, or neither.

            ``is_grid`` hides every Scrumming group.
            ``ModeSelectionPage.is_grid`` returns False, so no caller
            reaches that branch.
            """
            self._is_grid = is_grid
            self._is_extractor = is_extractor
            scrum_visible = not is_grid and not is_extractor
            for g in (
                self._mode_group,
                self._scrum_group,
                self._adv_group,
                self._hedge_group,
                self._cb_group,
                self._risk_group,
                self._gates_group,
            ):
                g.setVisible(scrum_visible)
            self._extractor_group.setVisible(is_extractor)
            if is_extractor:
                self.setSubTitle(
                    "Configure base-currency chunk, artillery sizing, "
                    "and compounding-tier policy."
                )
            elif is_grid:
                self.setSubTitle("No configurable fields on this page.")
            else:
                self.setSubTitle(
                    "Configure target balance, scrumming interval, " "and compounding."
                )

        def isComplete(self) -> bool:
            """False while Target Balance still draws its refusal dash.

            ``_show_stored_target`` draws that dash for a stored default
            ``as_box_figure`` refused, so Finish refuses a bot whose target
            nobody entered.
            """
            if not getattr(self, "_target_refused", False):
                return True
            return bool(self._target_balance.specialValueText() == "")

        def get_config(self):
            """Return one key per widget this page draws, and no other key."""
            if getattr(self, "_is_extractor", False):
                return dict(
                    {
                        "extractor_chunk_size_usd": self._ext_chunk_size_usd.value(),
                        "extractor_artillery_size_usd": self._ext_artillery_size_usd.value(),
                        "extractor_scan_top_n": int(self._ext_scan_top_n.value()),
                        "extractor_scan_refresh_candles": int(
                            self._ext_scan_refresh.value()
                        ),
                        "extractor_exit_pct": self._ext_exit_pct.value(),
                        "trading_fee_pct": self._ext_trading_fee.value(),
                    }
                )
            cfg = {"visibility": self._visibility.currentData()}
            _max_ep = self._max_entry_px.value()
            _min_ep = self._min_entry_px.value()
            cfg.update(
                {
                    "stack_mode": self._stack_mode.isChecked(),
                    "split_distance": self._split_distance.value(),
                    "stack_tranche_count_target": int(self._stack_count.value()),
                    "stack_spacing_mode": self._stack_spacing.currentData(),
                    "scrumming_interval_pct": self._scrumming_interval.value(),
                    "bb_tolerance_pct": self._bb_tolerance.value(),
                    "proximity_boost_pct": self._proximity_boost.value(),
                    "bb_landing_strip_candles": self._ls_candles.value(),
                    "landing_strip_boost_pct": self._landing_strip_boost.value(),
                    "ta_timeframe": self._ta_timeframe.currentData(),
                    "target_balance": self._target_balance.value(),
                    "max_entry_price": (float(_max_ep) if _max_ep > 0 else None),
                    "min_entry_price": (float(_min_ep) if _min_ep > 0 else None),
                    "trading_fee_pct": self._trading_fee.value(),
                    "max_target_growth_pct": self._max_target_growth_pct.value(),
                    "scrum_read_timeframe": str(
                        self._scrum_read_tf.currentData() or ""
                    ),
                    "band_travel_pct": self._band_travel_pct.value(),
                    "hedge_rebalance_active": self._hedge_rebalance.isChecked(),
                    "hedge_balance": self._hedge_amount.value(),
                    "circuit_breaker_soft_pct": self._cb_soft_pct.value(),
                    "circuit_breaker_hard_pct": self._cb_hard_pct.value(),
                    "circuit_breaker_cooldown_candles": self._cb_cooldown.value(),
                    "max_cartridge_size_pct": self._max_cartridge_pct.value(),
                    "cartridge_boost_pct": self._cartridge_boost.value(),
                    "max_cartridge_smart": self._cartridge_smart_chk.isChecked(),
                    "max_cartridge_smart_ceiling_pct": self._cartridge_smart_ceiling.value(),
                    "position_ceiling_enabled": self._position_ceiling_enabled.isChecked(),
                    "position_ceiling_multiple": self._position_ceiling_multiple.value(),
                    "detonation_enabled": self._detonation_enabled.isChecked(),
                    "detonation_timeframe": self._detonation_timeframe.currentData(),
                    "detonation_confidence_min": self._detonation_confidence_min.value(),
                    "scrum_require_ta_bullish": self._gate_scrum_ta_chk.isChecked(),
                    "scrum_hold_in_uptrend": self._gate_scrum_uptrend_chk.isChecked(),
                    "scrum_defer_to_htf": self._gate_scrum_htf_chk.isChecked(),
                    "fold_require_ta_bearish": self._gate_fold_ta_chk.isChecked(),
                    "fold_defer_to_htf": self._gate_fold_htf_chk.isChecked(),
                }
            )
            from .main_tabs.bot_wizard_surface import details_field

            for name, box in self._details_boxes.items():
                cfg[details_field(name)] = (
                    box.isChecked() if isinstance(box, QCheckBox) else box.value()
                )
            # The two flags set_market holds, not the widget's visibility: a
            # child reads invisible while the wizard window is still hidden.
            if getattr(self, "_market_whole_unit", False):
                cfg["whole_unit_opening_units"] = int(
                    self._whole_unit_open_units.value()
                )
            if getattr(self, "_market_expires", False):
                cfg.update(
                    {
                        "expiry_close_action": self._expiry_close.currentData(),
                        "expiry_lead_mode": self._expiry_lead_mode.currentData(),
                        "expiry_lead_fraction": self._expiry_lead_fraction.value(),
                        "expiry_lead_days": self._expiry_lead_days.value(),
                        "expiry_horizon_days": self._expiry_horizon.value(),
                    }
                )
            return cfg

    class PhantomConfigPage(QWizardPage):
        def __init__(self, defaults: dict, parent=None):
            super().__init__(parent)
            self.setAccessibleName("Phantom Config Page")
            from src.gui.main_tabs.bot_wizard_surface import (
                LABEL_TEXTS,
                PAGE_SUBTITLES,
                PHANTOM,
                PHANTOM_TIMEFRAMES,
            )

            self.setTitle("Phantom Bots")
            self.setSubTitle(PAGE_SUBTITLES[PHANTOM])
            self._exchange_id: str | None = None
            self._parent_timeframe: str = ""
            from src.core.settings import AppSettings

            self._stored_timeframe = str(
                (defaults or {}).get("default_phantom_timeframe")
                or AppSettings().default_phantom_timeframe
            )
            self._stored_lock_candles = int(
                (defaults or {}).get("default_lock_candle_count")
                or AppSettings().default_lock_candle_count
            )
            layout = QVBoxLayout(self)
            self._enable = QCheckBox("Enable Phantom Bots")
            set_description(self._enable, BOT_WIZARD_DESCRIPTIONS["phantom_enable"])
            self._enable.setChecked(
                bool(
                    (defaults or {}).get(
                        "default_enable_phantoms",
                        AppSettings().default_enable_phantoms,
                    )
                )
            )
            layout.addWidget(self._enable)
            layout.addWidget(QLabel(LABEL_TEXTS["phantom_timeframes_heading"]))
            self._tf_checks: dict[str, QCheckBox] = {}
            tf_row = QHBoxLayout()
            for tf in PHANTOM_TIMEFRAMES:
                cb = QCheckBox(tf)
                set_description(cb, PHANTOM_CHECK_FORMAT.format(timeframe=tf))
                cb.setChecked(False)
                cb.toggled.connect(
                    lambda ticked, name=tf: self._on_timeframe_toggled(name, ticked)
                )
                self._tf_checks[tf] = cb
                tf_row.addWidget(cb)
            layout.addLayout(tf_row)
            lock_group = QGroupBox("Higher-TF Lock Duration")
            lf = QFormLayout(lock_group)
            self._lock_candles = QSpinBox()
            self._lock_candles.setRange(1, 10)
            self._lock_candles.setValue(self._stored_lock_candles)
            set_description(self._lock_candles, BOT_WIZARD_DESCRIPTIONS["lock_candles"])
            lf.addRow("Candles to lock:", self._lock_candles)
            layout.addWidget(lock_group)
            layout.addStretch()

        def _timeframe_refusal(self, timeframe: str) -> str:
            """The line refusing ``timeframe``, empty when a phantom can run it.

            A timeframe at or below ``_parent_timeframe``, or one the venue
            does not offer, can never reach the Comp field.
            """
            from src.gui.main_tabs.bot_wizard_surface import (
                PHANTOM_NOT_HIGHER_FORMAT,
                PHANTOM_NOT_OFFERED_FORMAT,
                PHANTOM_UNKNOWN_EXCHANGE,
            )
            from src.trading.phantom_balance import is_higher_tf

            if not is_higher_tf(timeframe, self._parent_timeframe):
                return PHANTOM_NOT_HIGHER_FORMAT.format(
                    timeframe=timeframe, parent=self._parent_timeframe
                )
            box = self._tf_checks[timeframe]
            if not box.isEnabled():
                return PHANTOM_NOT_OFFERED_FORMAT.format(
                    timeframe=timeframe,
                    exchange=self._exchange_id or PHANTOM_UNKNOWN_EXCHANGE,
                )
            return ""

        def _on_timeframe_toggled(self, timeframe: str, ticked: bool) -> None:
            """Keep the selection at one box, refusing one that cannot run.

            Ticking clears every other box. A refused box clears itself and
            carries the reason in its tool tip.
            """
            if not ticked:
                return
            box = self._tf_checks[timeframe]
            refused = self._timeframe_refusal(timeframe)
            if refused:
                set_description(box, refused)
                box.blockSignals(True)
                box.setChecked(False)
                box.blockSignals(False)
                return
            for name, other in self._tf_checks.items():
                if name != timeframe and other.isChecked():
                    other.blockSignals(True)
                    other.setChecked(False)
                    other.blockSignals(False)

        def get_config(self):
            checked = [
                tf
                for tf, cb in self._tf_checks.items()
                if cb.isChecked() and not self._timeframe_refusal(tf)
            ]
            return {
                "enable_phantoms": self._enable.isChecked(),
                "phantom_timeframes": checked,
                "lock_candle_count": self._lock_candles.value(),
            }

        def set_exchange_id(self, exchange_id: str | None) -> None:
            """Disable phantom-TF checkboxes for TFs the
            exchange does not support. Keeps the layout stable
            (checkboxes still visible, but greyed and unchecked) so the
            operator can SEE which TFs are unavailable on this exchange.
            """
            self._exchange_id = exchange_id
            try:
                from src.exchange.timeframes import available_timeframes
            except Exception:
                return
            allowed = set(available_timeframes(exchange_id))
            for tf, cb in self._tf_checks.items():
                supported = tf in allowed
                cb.setEnabled(supported)
                if not supported and cb.isChecked():
                    cb.setChecked(False)
                state = (
                    PHANTOM_SUPPORTED_TEXT
                    if supported
                    else PHANTOM_UNSUPPORTED_FORMAT.format(
                        exchange=exchange_id or PHANTOM_UNKNOWN_EXCHANGE
                    )
                )
                set_description(
                    cb, PHANTOM_TOOL_TIP_FORMAT.format(timeframe=tf, state=state)
                )

        def set_parent_timeframe(self, ta_timeframe: str | None) -> None:
            """Tick the stored phantom timeframe, refusing one the bot cannot use.

            Every box takes ``_timeframe_refusal`` as its tool tip, so a
            timeframe at or below ``ta_timeframe`` says why before it is
            clicked. A box the operator has already ticked keeps his choice.
            """
            self._parent_timeframe = str(ta_timeframe or "")
            for name, box in self._tf_checks.items():
                refused = self._timeframe_refusal(name)
                if refused:
                    set_description(box, refused)
            if any(one.isChecked() for one in self._tf_checks.values()):
                return
            cb = self._tf_checks.get(self._stored_timeframe)
            if cb is None:
                return
            cb.setChecked(True)

        def validatePage(self) -> bool:
            """Refuse to leave the page when the API load monitor says the
            phantom set would breach the venue's call-rate threshold.

            Offers Back to adjust or Continue anyway, and counts the same
            timeframes ``get_config`` hands on.
            """
            if not self._enable.isChecked():
                return True
            checked = self.get_config()["phantom_timeframes"]
            if not checked:
                return True
            ex_id = self._exchange_id or ""
            if not ex_id:
                return True
            try:
                from src.exchange.api_load_monitor import get_load_monitor

                mon = get_load_monitor()
                allow, reason = mon.should_allow_new_phantom_set(ex_id, len(checked))
            except Exception:  # noqa: BLE001 - monitor best-effort
                return True
            if allow:
                return True
            try:
                from PySide6.QtWidgets import QMessageBox
            except Exception:  # noqa: BLE001 - dialog best-effort
                return True
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Phantom Bots — API load warning")
            box.setText(
                f"Enabling {len(checked)} phantom(s) on "
                f"{ex_id} may exceed the API-load safety "
                f"threshold.\n\n{reason}"
            )
            box.setInformativeText(
                "Choose Back to reduce timeframes or disable phantoms. "
                "Choose Continue to proceed anyway (the bot will still "
                "be created; individual API calls may throttle)."
            )
            back_btn = box.addButton("Back to adjust", QMessageBox.RejectRole)
            box.addButton("Continue anyway", QMessageBox.AcceptRole)
            box.setDefaultButton(back_btn)
            box.exec()
            clicked = box.clickedButton()
            return clicked is not back_btn

    class BotCreationWizard(QWizard):
        def __init__(
            self,
            exchanges: list[dict],
            defaults: dict,
            parent=None,
            sector: str = "",
        ):
            """``sector`` is the layer New Bot was pressed on, and it decides
            the target list and the unit rule the parameter page states."""
            super().__init__(parent)
            from .main_tabs.bot_wizard_surface import normalise_sector

            self._sector = normalise_sector(sector)
            self.setWindowTitle("Create Auto Trader")
            self.setAccessibleName("Create Auto Trader")
            self.setAccessibleDescription(
                "Creates one bot. Pick the mode, then the pair or the "
                "pool, then the trading parameters."
            )
            self.setMinimumSize(700, 550)
            self.resize(1100, 750)
            for which, step in (
                (QWizard.WizardButton.BackButton, WALK_BACK),
                (QWizard.WizardButton.NextButton, WALK_NEXT),
                (QWizard.WizardButton.CancelButton, WALK_CANCEL),
                (QWizard.WizardButton.FinishButton, WALK_FINISH),
            ):
                set_description(self.button(which), WALK_TOOLTIPS[step])
            self._asset_page = AssetSelectionPage(
                exchanges, sector=self._sector, figures=self._bot_figures
            )
            self._mode_page = ModeSelectionPage(sector=self._sector)
            self._extractor_pool_page = ExtractorPoolPage(exchanges)
            self._params_page = TradingParamsPage(defaults)
            self._phantom_page = PhantomConfigPage(defaults)
            self.setPage(PAGE_ASSET, self._asset_page)
            self.setPage(PAGE_MODE, self._mode_page)
            self.setPage(PAGE_EXTRACTOR_POOL, self._extractor_pool_page)
            self.setPage(PAGE_PARAMS, self._params_page)
            self.setPage(PAGE_PHANTOM, self._phantom_page)
            self.setStartId(PAGE_MODE)
            self.currentIdChanged.connect(self._on_page_changed)
            self.finished.connect(self._end_market_waits)

        def _end_market_waits(self, code: int = 0) -> None:
            """End both pages' market loads and the asset page's price reads once the wizard closes with *code*."""
            del code
            self._asset_page.end_market_waits()
            self._asset_page.end_price_waits()
            self._extractor_pool_page.end_market_waits()

        def _bot_figures(self) -> tuple:
            """The Target Balance and Opposing Trade Interval ``_params_page`` holds, else ``VARIANT_FIGURE_DEFAULTS`` before it exists."""
            from .main_tabs.bot_wizard_surface import VARIANT_FIGURE_DEFAULTS

            page = getattr(self, "_params_page", None)
            if page is None:
                return VARIANT_FIGURE_DEFAULTS
            return (page._target_balance.value(), page._scrumming_interval.value())

        def set_exchange_source(self, connectors, schedule) -> None:
            """Hand the asset page the getter of the window's held connections and the ``schedule`` its price read asks through."""
            self._asset_page.set_exchange_source(connectors, schedule)

        def _on_page_changed(self, page_id):
            if page_id == PAGE_ASSET:
                self._asset_page.write_picked()
            if page_id == PAGE_PARAMS:
                self._params_page.set_mode(
                    self._mode_page.is_grid(),
                    is_extractor=self._mode_page.is_extractor(),
                )
                # The picked venue's documented sizes replace the combo's entries.
                try:
                    eid = self._asset_page._exchange.currentData()
                    self._params_page.set_exchange_id(eid)
                except Exception as _tf_exc:  # noqa: BLE001 - TF-filter best-effort
                    logger.debug("params_page.set_exchange_id failed: %s", _tf_exc)
                if self._mode_page.is_extractor():
                    self._params_page.set_market(
                        "", None, picked=False, rate=self._asset_page.target_rate()
                    )
                else:
                    self._params_page.set_market(
                        self._asset_page.target_unit_rule(),
                        self._asset_page.target_price(),
                        picked=bool(self._asset_page._target.currentData()),
                        expires=self._asset_page.target_expires(),
                        rules=self._asset_page.target_rules(),
                        sector=self._asset_page._sector,
                        rate=self._asset_page.target_rate(),
                    )
            elif page_id == PAGE_PHANTOM:
                try:
                    eid = self._asset_page._exchange.currentData()
                    self._phantom_page.set_exchange_id(eid)
                except Exception as _ph_tf_exc:  # noqa: BLE001 - TF-filter best-effort
                    logger.debug("phantom_page.set_exchange_id failed: %s", _ph_tf_exc)
                try:
                    self._phantom_page.set_parent_timeframe(
                        self._params_page._ta_timeframe.currentData()
                    )
                except Exception as _ph_parent_exc:  # noqa: BLE001 - seed best-effort
                    logger.debug(
                        "phantom_page.set_parent_timeframe failed: %s", _ph_parent_exc
                    )

        def nextId(self):
            current = self.currentId()
            if current == PAGE_MODE:
                if self._mode_page.is_extractor():
                    return PAGE_EXTRACTOR_POOL
                return PAGE_ASSET
            if current == PAGE_ASSET:
                return PAGE_PARAMS
            if current == PAGE_EXTRACTOR_POOL:
                return PAGE_PARAMS
            if current == PAGE_PARAMS:
                if self._mode_page.is_extractor():
                    return -1
                return PAGE_PHANTOM
            if current == PAGE_PHANTOM:
                return -1
            return current + 1

        def untradeable_reason(self) -> str:
            """Why no built bot variant trades the picked market, empty while one
            does and empty for the Extractor, which picks no single market."""
            if self._mode_page.is_extractor():
                return ""
            self._asset_page.write_picked()
            return self._asset_page.target_reason()

        def accept(self) -> None:
            """Create the bot, refusing a market no built bot variant trades.

            The refusal names the market and the variant it needs, and the wizard
            stays open on the page the operator pressed Finish from.
            """
            held = self.untradeable_reason()
            if held:
                from PySide6.QtWidgets import QMessageBox

                from .main_tabs.bot_wizard_surface import (
                    UNTRADEABLE_FORMAT,
                    UNTRADEABLE_TITLE,
                )

                box = QMessageBox(self)
                box.setIcon(QMessageBox.Warning)
                box.setWindowTitle(UNTRADEABLE_TITLE)
                box.setText(UNTRADEABLE_FORMAT.format(reason=held))
                box.exec()
                return
            super().accept()

        def get_bot_config(self):
            config = {}
            if self._mode_page.is_extractor():
                config["mode"] = "extractor"
                config.update(self._extractor_pool_page.get_config())
            else:
                config["mode"] = "scrumming"
                config.update(self._asset_page.get_config())
            config.update(self._params_page.get_config())
            if config["mode"] == "extractor":
                config["enable_phantoms"] = False
                config["profit_folding_active"] = False
            else:
                config.update(self._phantom_page.get_config())
            from .main_tabs.bot_wizard_surface import with_new_bot_weights

            return with_new_bot_weights(config)
