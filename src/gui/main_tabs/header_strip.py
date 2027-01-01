"""``HeaderStripMixin`` builds the header stat strip of the main window."""

from __future__ import annotations

from functools import partial
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)


from .asset_class_surface import BUTTON_TEXT_PAD as CLASS_BUTTON_TEXT_PAD
from .asset_class_surface import GROUP_SPACING_PX as CLASS_GROUP_SPACING
from ..tooltips import set_description


class SectorUnknown(RuntimeError):
    """Raised when the window holds no active asset class to read.

    ``asset_class_surface.normalise`` answers the first declared class for a
    name it does not recognise, so a caller reading the sector through a
    default takes ``crypto`` for an absent one. Callers catch this instead and
    refuse, so no screen opens on a sector the operator is not on.
    """


class ClassGroupBar(QWidget):
    """The segmented asset class group, one square holding one segment per class.

    ``set_labels`` keeps each button's full class name, and every resize
    re-elides that name to the width its own segment has.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._labels: dict = {}
        self._pages = QStackedLayout(self)
        self._pages.setContentsMargins(0, 0, 0, 0)
        self.setAccessibleName("Asset class group")
        self.setAccessibleDescription(
            "One segment per asset class, in one square. The active class "
            "filters the exchanges and bots every tab shows."
        )

    def add_page(self, page: QWidget) -> None:
        """Stack ``page`` in the square, drawn only while ``show_page`` names it."""
        self._pages.addWidget(page)

    def show_page(self, page: QWidget) -> None:
        """Draw ``page`` in the square through ``_fit_page``, then fit every label to its segment."""
        self._pages.setCurrentWidget(page)
        self._fit_page(page)
        self._elide()

    def fit_pages(self) -> None:
        """Run ``_fit_page`` on every stacked page, shown or not, then fit every label to its segment."""
        for at in range(self._pages.count()):
            held = self._pages.widget(at)
            if held is not None:
                self._fit_page(held)
        self._elide()

    def _fit_page(self, page: QWidget) -> None:
        """Lay ``page`` out across the whole square, so each button holds its own segment's width."""
        page.setGeometry(self.rect())
        held = page.layout()
        if held is not None:
            held.setGeometry(page.rect())

    def set_labels(self, labels: dict) -> None:
        """Hold the full name every button draws before elision."""
        self._labels = dict(labels)
        self._elide()

    def set_side(self, side: int) -> None:
        """Fix both of the square's sides to ``side`` pixels.

        The same number reaches the React page, so neither variant measures a
        row height and the two squares cannot differ in size.
        """
        self.setFixedSize(int(side), int(side))

    def resizeEvent(self, event):
        """Re-elide every label to the width its own segment now has."""
        super().resizeEvent(event)
        self._elide()

    # OVERTAKEN, quoted whole:
    #   "Shorten each button's text to the room that button now has."
    # True today: a name too wide for one line breaks on a space before it is
    # shortened, because a segment of six is tall enough for two lines.
    def _elide(self) -> None:
        """Shorten each button's text to the room that button now has."""
        for button, full in self._labels.items():
            room = max(button.width() - CLASS_BUTTON_TEXT_PAD, 0)
            button.setText(self._fitted(button, full, room))

    def _fitted(self, button, full: str, room: int) -> str:
        """One class name on one line, broken over two, or shortened to ``room``.

        The break is the last space leaving both lines inside ``room``, which
        is where a browser breaks the same name.
        """
        metrics = button.fontMetrics()

        def whole(text: str) -> bool:
            return metrics.elidedText(text, Qt.ElideRight, room) == text

        if whole(full):
            return full
        for at in range(len(full) - 1, 0, -1):
            if full[at] != " ":
                continue
            head = full[:at]
            tail = full[at + 1 :]
            if whole(head) and whole(tail):
                return head + "\n" + tail
        return metrics.elidedText(full, Qt.ElideRight, room)


def _spendable_profits_class() -> type:
    """The strip class the running variant draws, Qt or React."""
    from ..variant_surface import SPENDABLE_PROFITS, surface_class

    return surface_class(SPENDABLE_PROFITS)


def _counter_panel_class() -> type:
    """The grey counters panel class the running variant draws, by the stat card's own switch."""
    from ..variant_surface import DASHBOARD_STAT_CARD, draws_react

    if draws_react(DASHBOARD_STAT_CARD):
        from ..react_dashboard_stat_card import CounterPanelReact

        return CounterPanelReact
    from ..widgets.dashboard_stat_card import CounterPanel

    return CounterPanel


class HeaderStripMixin:
    """``HeaderStripMixin`` owns the header strip widgets.

    ``_build_header_strip`` lays out two equal halves: the spendable-profits
    strip, then the grey counters panel and the segmented ``ClassGroupBar``.
    """

    # MainWindow supplies these; the bare annotations create no attribute.
    _update_mode_btn_style: Callable[..., Any]
    _push_live_tab: Callable[..., Any]
    setCentralWidget: Callable[..., Any]
    setWindowTitle: Callable[..., Any]

    # TradingTabMixin builds these; select_asset_class reads them by name.
    _trading_stack: Any
    _class_layers: dict
    _crypto_tab_widget: Any
    _stock_tab_widget: Any
    _crypto_exchange_tabs: dict
    _stock_exchange_tabs: dict
    _crypto_placeholder: Any
    _stock_placeholder: Any
    _unlayered_title: Any
    _unlayered_note: Any
    _tab_widget: Any
    _exchange_tabs: Any
    _empty_placeholder: Any
    _status_log: Any
    _settings: Any

    # _build_class_group assigns these.
    _class_group: dict
    _class_group_widget: Any
    _asset_class: str
    _class_sector_page: Any
    _class_layer_pages: dict
    _class_group_buttons: dict

    # _build_header_strip fills these: one line per COUNTER_CARDS entry, and
    # the grey counters panel under COUNTERS_SLOT.
    _stat_cards: dict
    _stat_panels: dict

    def _build_class_group(self) -> QWidget:
        """Build the one square the asset classes segment, on the header top row.

        One checkable button per ``asset_class_surface.asset_classes`` entry
        sits at its ``segment_cell`` in a ``QGridLayout`` of zero spacing.
        """
        from .asset_class_surface import (
            asset_classes,
            class_buttons,
            grid_margins_px,
            grid_shape,
            group_side_px,
            has_group_layer,
            normalise,
            segment_size_px,
        )

        stored = None
        settings = getattr(self, "_settings", None)
        if settings is not None and hasattr(settings, "get"):
            stored = settings.get("active_asset_class", None)
        self._asset_class = normalise(stored)
        self._trading_mode = self._asset_class

        rows, columns = grid_shape()
        holder = ClassGroupBar()
        sectors = QWidget()
        sectors.setAccessibleName("Asset class sectors")
        grid = QGridLayout(sectors)
        grid.setContentsMargins(*grid_margins_px())
        grid.setHorizontalSpacing(CLASS_GROUP_SPACING)
        grid.setVerticalSpacing(CLASS_GROUP_SPACING)
        for at in range(columns):
            grid.setColumnStretch(at, 1)
        for at in range(rows):
            grid.setRowStretch(at, 1)

        self._class_buttons = QButtonGroup(holder)
        self._class_buttons.setExclusive(True)
        self._class_group = {}
        self._class_names: dict = {}
        segment_w, segment_h = segment_size_px()

        for model in class_buttons(self._asset_class):
            button = QPushButton(model["text"])
            button.setCheckable(True)
            button.setChecked(model["class"] == self._asset_class)
            set_description(button, model["tooltip"])
            button.setStyleSheet(model["style_sheet"])
            # Preferred, never Minimum: the group must give width back to the
            # counters when the window is narrow.
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            button.setMinimumSize(segment_w, segment_h)
            button.clicked.connect(partial(self._on_class_clicked, model["class"]))
            self._class_buttons.addButton(button)
            self._class_group[model["class"]] = button
            self._class_names[model["class"]] = model["text"]
            grid.addWidget(
                button,
                int(model["row"]),
                int(model["grid_column"]),
                1,
                int(model["column_span"]),
            )

        holder.add_page(sectors)
        self._class_sector_page = sectors
        self._class_layer_pages = {}
        self._class_group_buttons = {}
        for key in asset_classes():
            if has_group_layer(key):
                self._class_layer_pages[key] = self._build_group_pages(key)
                for page in self._class_layer_pages[key]:
                    holder.add_page(page)

        holder.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        holder.set_side(group_side_px())
        # fit_pages lays out every grid before set_labels, so each name is
        # fitted to the width its own segment ends at.
        holder.fit_pages()
        labels = {
            button: self._class_names[key] for key, button in self._class_group.items()
        }
        for held in self._class_group_buttons.values():
            labels.update({button: group for group, button in held.items()})
        holder.set_labels(labels)
        self._class_group_widget = holder
        return holder

    def _build_group_pages(self, key: str) -> list:
        """One ``_build_group_layer`` page for each page ``layer_page_count`` gives ``key``."""
        from .asset_class_surface import layer_page_count

        return [self._build_group_layer(key, at) for at in range(layer_page_count(key))]

    def _build_group_layer(self, key: str, at: int = 0) -> QWidget:
        """Build page ``at`` of one class's layer: each ``group_buttons`` cell at its place in a ``QGridLayout``."""
        from .asset_class_surface import (
            LAYER_CELLS,
            display_name,
            grid_margins_px,
            grid_shape,
            group_buttons,
            segment_size_px,
        )

        page = QWidget()
        page.setAccessibleName(f"{display_name(key)} groups, page {at + 1}")
        rows, columns = grid_shape(LAYER_CELLS)
        grid = QGridLayout(page)
        grid.setContentsMargins(*grid_margins_px(LAYER_CELLS))
        grid.setHorizontalSpacing(CLASS_GROUP_SPACING)
        grid.setVerticalSpacing(CLASS_GROUP_SPACING)
        for at in range(columns):
            grid.setColumnStretch(at, 1)
        for at in range(rows):
            grid.setRowStretch(at, 1)
        segment_w, segment_h = segment_size_px(LAYER_CELLS)
        held: dict = self._class_group_buttons.setdefault(key, {})
        for model in group_buttons(key, "", at):
            if "arrows" in model:
                cell: QWidget = self._arrow_pair(model)
            else:
                button = QPushButton(model["text"])
                button.setCheckable(True)
                button.setStyleSheet(model["style_sheet"])
                set_description(button, model["tooltip"])
                button.clicked.connect(partial(self._on_group_clicked, model["group"]))
                held[model["group"]] = button
                cell = button
            cell.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            cell.setMinimumSize(segment_w, segment_h)
            grid.addWidget(
                cell,
                int(model["row"]),
                int(model["grid_column"]),
                1,
                int(model["column_span"]),
            )
        return page

    def _arrow_pair(self, model: dict) -> QFrame:
        """Build the layer's arrow cell: ``ARROW_BACK`` runs ``_on_layer_back``, any other arrow ``_on_layer_page``."""
        from .asset_class_surface import ARROW_BACK

        frame = QFrame()
        frame.setStyleSheet(model["style_sheet"])
        frame.setAccessibleName("Layer arrows")
        row = QHBoxLayout(frame)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addStretch(1)
        for arrow in model["arrows"]:
            button = QPushButton(arrow["text"])
            button.setStyleSheet(arrow["style_sheet"])
            button.setEnabled(bool(arrow["enabled"]))
            button.setFixedWidth(int(model["arrow_width_px"]))
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
            button.setAccessibleName(arrow["tooltip"])
            set_description(button, arrow["tooltip"])
            if arrow["role"] == ARROW_BACK:
                button.clicked.connect(self._on_layer_back)
            else:
                button.clicked.connect(
                    partial(self._on_layer_page, model["class"], int(arrow["page"]))
                )
            row.addWidget(button)
        row.addStretch(1)
        return frame

    def active_sector(self) -> str:
        """The asset class the operator has active, never a guessed default.

        ``_build_class_group`` and ``select_asset_class`` are the only writers
        of ``_asset_class``, so a window carrying none never reached either.
        That is a fault, and it raises ``SectorUnknown`` rather than answering
        the first declared class.
        """
        from .asset_class_surface import normalise

        held = getattr(self, "_asset_class", None)
        if not held:
            raise SectorUnknown(
                "the window holds no active asset class; "
                "the header strip's class group never built"
            )
        return normalise(held)

    def _on_class_clicked(self, name: str) -> None:
        """Hand one segmented button's press to the window's class selector."""
        chooser = getattr(self, "select_asset_class", None)
        if callable(chooser):
            chooser(name)

    def _on_group_clicked(self, group: str) -> None:
        """Hand one group button's press to the window's ``select_class_group``."""
        chooser = getattr(self, "select_class_group", None)
        if callable(chooser):
            chooser(group)

    def _on_layer_back(self) -> None:
        """Hand the red arrow's press to the window's ``close_class_layer``."""
        closer = getattr(self, "close_class_layer", None)
        if callable(closer):
            closer()

    def select_asset_class(self, name: Any) -> None:
        """Make one asset class active, and store it for the next launch.

        The layer a class carries becomes the current ``_trading_stack`` page;
        a class with no layer draws ``_show_unlayered_class``.
        """
        from . import class_filter_surface
        from .asset_class_surface import (
            has_layer,
            layer_page,
            normalise,
            selection_log,
            window_title,
        )

        key = normalise(name)
        self._asset_class = key
        self._trading_mode = key
        class_filter_surface.set_active_group("")

        stack = getattr(self, "_trading_stack", None)
        if stack is not None:
            if not has_layer(key):
                self._show_unlayered_class(key)
            else:
                stack.setCurrentIndex(layer_page(key))
                held = (getattr(self, "_class_layers", None) or {}).get(key) or {}
                self._tab_widget = held.get("tabs")
                self._exchange_tabs = held.get("exchange_tabs", {})
                self._empty_placeholder = held.get("placeholder")

        self.setWindowTitle(window_title(key))
        self._status_log.log(selection_log(key), "info")
        self._store_asset_class(key)
        self._sync_class_group()
        self._show_class_page(key)
        self._retitle_add_exchange()
        self._push_live_tab({"layer": key, "asset_class": key})
        self._update_mode_btn_style()

    def select_class_group(self, group: Any) -> None:
        """Make one group of the active class the active group, and check its button."""
        from . import class_filter_surface
        from .asset_class_surface import group_log

        held = class_filter_surface.set_active_group(group)
        self._sync_group_buttons()
        self._status_log.log(group_log(self._asset_class, held), "info")

    def close_class_layer(self) -> None:
        """Clear the active group and draw the sector buttons, ``_asset_class`` still checked."""
        from . import class_filter_surface
        from .asset_class_surface import group_log

        class_filter_surface.set_active_group("")
        holder = getattr(self, "_class_group_widget", None)
        if holder is not None:
            holder.show_page(self._class_sector_page)
        self._sync_group_buttons()
        self._status_log.log(group_log(self._asset_class, ""), "info")

    def _show_class_page(self, key: Any, at: int = 0) -> None:
        """Draw page ``at`` of ``key``'s ``_class_layer_pages``, else the sector page."""
        holder = getattr(self, "_class_group_widget", None)
        if holder is None:
            return
        pages = (getattr(self, "_class_layer_pages", None) or {}).get(key) or []
        held = pages[min(max(at, 0), len(pages) - 1)] if pages else None
        holder.show_page(held if held is not None else self._class_sector_page)
        self._sync_group_buttons()

    def _on_layer_page(self, key: str, at: int) -> None:
        """Draw page ``at`` of ``key``'s layer for a blue arrow's press, keeping the active group."""
        self._show_class_page(key, at)

    def _sync_group_buttons(self) -> None:
        """Check the button ``active_group`` names on every layer, and clear the rest."""
        from . import class_filter_surface

        active = class_filter_surface.active_group()
        for held in (getattr(self, "_class_group_buttons", None) or {}).values():
            for group, button in held.items():
                was = button.blockSignals(True)
                button.setChecked(group == active)
                button.blockSignals(was)

    def _store_asset_class(self, key: Any) -> None:
        """Write the active asset class into settings for the next launch."""
        settings = getattr(self, "_settings", None)
        if settings is None or not hasattr(settings, "set"):
            return
        try:
            settings.set("active_asset_class", key)
        except (KeyError, TypeError) as exc:
            self._status_log.log(f"Asset class not stored: {exc}", "warning")

    def _show_unlayered_class(self, key: Any) -> None:
        """Draw the page a class with no trading layer shows."""
        from .asset_class_surface import class_state
        from .trading_tab import unlayered_title

        page = getattr(self, "_unlayered_page", None)
        if page is None:
            return
        self._unlayered_title.setText(unlayered_title(key))
        self._unlayered_note.setText(class_state(key)["note"])
        self._trading_stack.setCurrentWidget(page)
        self._tab_widget = None
        self._exchange_tabs = {}
        self._empty_placeholder = page

    def _retitle_add_exchange(self) -> None:
        """Relabel every Add Exchange button for the active asset class."""
        from .asset_class_surface import (
            add_exchange_enabled,
            add_exchange_label,
            add_exchange_tooltip,
        )

        key = getattr(self, "_asset_class", "crypto")
        text = add_exchange_label(key)
        tip = add_exchange_tooltip(key)
        live = add_exchange_enabled(key)
        for button in getattr(self, "_add_exchange_buttons", ()):
            button.setText(text)
            set_description(button, tip)
            button.setEnabled(live)

    def _sync_class_group(self) -> None:
        """Check the button the active class names, and leave the rest clear."""
        from .asset_class_surface import class_button

        active = getattr(self, "_asset_class", None)
        for key, button in (getattr(self, "_class_group", None) or {}).items():
            model = class_button(key, active)
            was = button.blockSignals(True)
            button.setChecked(model["checked"])
            button.blockSignals(was)
            set_description(button, model["tooltip"])

    def _build_counters(self) -> Any:
        """Build the grey counters panel: one segment per ``COUNTER_SEGMENTS`` entry.

        Each ``COUNTER_CARDS`` line lands in ``_stat_cards``, and a clickable
        line arms its own press.
        """
        from . import header_strip_surface as surface

        panel = _counter_panel_class()()
        cards = {model["key"]: model for model in surface.COUNTER_CARDS}
        self._stat_cards = {}
        for declared in surface.COUNTER_SEGMENTS:
            segment = panel.add_segment(declared["key"])
            for key in declared["lines"]:
                model = cards[key]
                line = segment.add_line(
                    model["label"],
                    model["initial_text"],
                    money=model["format"] == surface.MONEY_FORMAT,
                    caption_colour=surface.counter_caption_colour(model),
                )
                line.set_value_skin(surface.counter_value_skin(model))
                set_description(line, surface.start_filled(model["tooltip"]))
                # set_value renders through mask_or once the dot is attached.
                line.attach_privacy_dot(model["field_id"])
                self._stat_cards[key] = line
                if model["clickable"]:
                    line.set_clickable(True)
                    action = surface.ACTIONS[f"{key}.clicked"]
                    line.clicked.connect(getattr(self, f"_{action}"))
        panel.setMinimumWidth(surface.counters_floor_w())
        self._stat_panels = {surface.COUNTERS_SLOT: panel}
        return panel

    def _build_header_strip(self) -> QVBoxLayout:
        """Build the central ``QWidget``.

        Returns the ``QVBoxLayout`` the main tab widget is added to.
        """
        from . import header_strip_surface as surface

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(6, 4, 6, 4)
        main_layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setSpacing(surface.TOP_ROW_SPACING_PX)
        top_row.setContentsMargins(0, 0, 0, 0)

        # Both halves floor at half_floor_w and take one share each, so they
        # draw equal and their edge sits at the row's centre.
        self._spendable_widget = _spendable_profits_class()()
        self._spendable_widget.setMinimumWidth(
            surface.slot_floor_w(surface.SPENDABLE_SLOT)
        )
        top_row.addWidget(
            self._spendable_widget,
            stretch=surface.slot_stretch(surface.SPENDABLE_SLOT),
        )

        counters_half = QWidget()
        counters_half.setAccessibleName("Header counters and asset class group")
        half_row = QHBoxLayout(counters_half)
        half_row.setSpacing(surface.TOP_ROW_SPACING_PX)
        half_row.setContentsMargins(0, 0, 0, 0)
        half_row.addWidget(self._build_counters(), surface.COUNTER_STRETCH)
        # The square takes no stretch, so it shrinks to its side and draws
        # against the row's right edge.
        half_row.addWidget(
            self._build_class_group(),
            surface.CLASS_GROUP_STRETCH,
            Qt.AlignVCenter | Qt.AlignRight,
        )
        counters_half.setMinimumWidth(surface.slot_floor_w(surface.COUNTERS_SLOT))
        top_row.addWidget(
            counters_half,
            stretch=surface.slot_stretch(surface.COUNTERS_SLOT),
        )

        self._header_strip_container = QWidget()
        self._header_strip_container.setLayout(top_row)
        # The panels' seven-row grids grow; the row keeps its square's height.
        self._header_strip_container.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed
        )
        main_layout.addWidget(self._header_strip_container)

        return main_layout
