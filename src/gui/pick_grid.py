"""Create Bot's Qt pick grids, shared by the Live, Paper and Simulator wizards.

``PickGrid`` draws one ``bot_wizard_surface.asset_grid`` answer, ``PickGridsMixin``
runs the ``ASSET_GRIDS`` on an asset page, ``SectorModePage`` is the mode page
reading ``mode_offer`` and ``variants_line``, and ``VenueStateWatch`` follows
``credential_state.state_path``.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Callable, Optional

from PySide6.QtCore import QFileSystemWatcher, QObject
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGridLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QWizardPage,
)

from .descriptions import BOT_WIZARD_DESCRIPTIONS
from .main_tabs import asset_class_surface as acs
from .main_tabs import bot_wizard_surface as surface
from .main_tabs import settings_dialog_surface as sds
from .settings_dialog import VenueArrayPanel
from .tooltips import set_description

logger = logging.getLogger("acervator.gui")

#: What a screen reader says of one grid's button area.
PICK_GRID_DESCRIPTION = "One button per entry of this page. Press one to pick it."


class PickGrid(QWidget):
    """One Create Bot grid: its heading, one page of buttons in a ``VenueArrayPanel``, its note and its pages button."""

    def __init__(
        self,
        name: str,
        on_pick: Callable[[str, Any], None],
        on_page: Callable[[str, int], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the empty grid ``name``, reporting a press to ``on_pick`` and a page turn to ``on_page``."""
        super().__init__(parent)
        heading = surface.GRID_HEADINGS.get(name, name)
        self.setAccessibleName(heading)
        self._name = name
        self._on_pick = on_pick
        self._on_page = on_page
        self._next_page = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._heading = QLabel(heading, self)
        self._array = VenueArrayPanel(self)
        self._array.setAccessibleName(heading)
        self._array.setAccessibleDescription(PICK_GRID_DESCRIPTION)
        self._array.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._grid = QGridLayout(self._array)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(acs.GROUP_SPACING_PX)
        self._grid.setVerticalSpacing(acs.GROUP_SPACING_PX)
        self._group = QButtonGroup(self._array)
        self._group.setExclusive(True)
        self._note = QLabel("", self)
        self._note.setWordWrap(True)
        self._pages = QPushButton(self)
        self._pages.setAccessibleName(heading)
        self._pages.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._pages.clicked.connect(self._turn_page)
        for one in (self._heading, self._array, self._note, self._pages):
            layout.addWidget(one)

    def show_grid(self, grid: dict, icons: Optional[QComboBox] = None) -> None:
        """Draw one ``asset_grid`` answer: each cell at its row and column, the note, and the pages button.

        A cell whose value is a row of ``icons`` carries that row's icon at ``icons.iconSize``.
        """
        while self._grid.count():
            taken = self._grid.takeAt(0)
            gone = taken.widget() if taken is not None else None
            if gone is not None:
                self._group.removeButton(gone)
                gone.setParent(None)
                gone.deleteLater()
        cells = list(grid.get("cells") or [])
        tall = QFontMetrics(acs.segment_font()).lineSpacing() * sds.VENUE_BUTTON_LINES
        wide = int(cells[0].get("columns", 1)) if cells else 0
        rows = int(cells[0].get("rows", 1)) if cells else 0
        for at in range(sds.VENUE_GRID_COLUMNS):
            self._grid.setColumnStretch(at, 1 if at < wide else 0)
        for at in range(sds.venue_grid_shape(sds.VENUE_PAGE_HOLDS)[0]):
            self._grid.setRowStretch(at, 1 if at < rows else 0)
        labels = {}
        for one in cells:
            press = QPushButton(str(one.get("text", "")), self._array)
            press.setAccessibleName(str(one.get("text", "")))
            press.setFont(acs.segment_font())
            press.setStyleSheet(str(one.get("style_sheet", "")))
            set_description(press, str(one.get("tooltip", "")))
            press.setCheckable(True)
            press.setChecked(bool(one.get("checked")))
            press.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            press.setMinimumHeight(tall)
            value = one.get("value")
            if icons is not None and type(value) is int and 0 <= value < icons.count():
                icon = icons.itemIcon(value)
                if not icon.isNull():
                    press.setIcon(icon)
                    press.setIconSize(icons.iconSize())
            press.clicked.connect(
                lambda *_ignored, value=one.get("value"): self._on_pick(
                    self._name, value
                )
            )
            self._group.addButton(press)
            self._grid.addWidget(
                press,
                int(one.get("row", 0)),
                int(one.get("grid_column", 0)),
                1,
                int(one.get("column_span", 1)),
            )
            labels[press] = str(one.get("text", ""))
        self._array.setVisible(bool(cells))
        note = str(grid.get("note") or "")
        self._note.setText(note)
        self._note.setVisible(bool(note))
        pages = dict(grid.get("pages") or {})
        self._next_page = int(pages.get("next", 0))
        self._pages.setText(str(pages.get("text", "")))
        set_description(self._pages, str(pages.get("tooltip", "")))
        self._pages.setStyleSheet(str(pages.get("style_sheet", "")))
        self._pages.setFont(acs.segment_font())
        self._pages.setMinimumHeight(tall)
        self._pages.setVisible(bool(pages.get("shown")))
        self._grid.activate()
        self._array.set_labels(labels)

    def _turn_page(self) -> None:
        """Report the page ``show_grid`` read as next to ``_on_page``."""
        self._on_page(self._name, self._next_page)


class VenueStateWatch(QObject):
    """Calls ``on_change`` with ``bot_wizard_surface.live_venue_states`` each time ``credential_state.state_path`` changes."""

    def __init__(self, on_change: Callable[[dict], None], parent=None) -> None:
        """Watch the state file, or its folder while the file does not exist yet."""
        super().__init__(parent)
        from src.exchange.credential_state import state_path

        self._on_change = on_change
        self._path = Path(state_path())
        self._watch = QFileSystemWatcher(self)
        self._watch.fileChanged.connect(self._changed)
        self._watch.directoryChanged.connect(self._changed)
        self._follow()

    def _follow(self) -> None:
        """Watch ``_path`` while it exists, and its folder until it does."""
        watched = set(self._watch.files()) | set(self._watch.directories())
        folder = str(self._path.parent)
        if self._path.exists():
            if str(self._path) not in watched:
                self._watch.addPath(str(self._path))
            if folder in watched:
                self._watch.removePath(folder)
        elif self._path.parent.exists() and folder not in watched:
            self._watch.addPath(folder)

    def _changed(self, _path: str = "") -> None:
        """Follow the file again and hand ``on_change`` the states read now."""
        self._follow()
        self._on_change(surface.live_venue_states())


def refused(wizard: QWidget, reason: str) -> bool:
    """Show ``UNTRADEABLE_FORMAT`` of ``reason`` in a warning box over ``wizard`` and answer True; answer False for no ``reason``."""
    if not reason:
        return False
    from PySide6.QtWidgets import QMessageBox

    box = QMessageBox(wizard)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle(surface.UNTRADEABLE_TITLE)
    box.setText(surface.UNTRADEABLE_FORMAT.format(reason=reason))
    box.exec()
    return True


def active_venues(items: list, states: Optional[dict]) -> list:
    """The venue ids among ``items`` pairs that ``bot_wizard_surface.venue_active`` holds under ``states``."""
    return [str(one[1]) for one in items if surface.venue_active(str(one[1]), states)]


class PickGridsMixin:
    """The ``bot_wizard_surface.ASSET_GRIDS`` on a Qt asset page, each drawn from a hidden drop-down the page keeps.

    The page holds ``_exchange``, ``_base`` and ``_target`` drop-downs, ``_sub_sector`` or None, ``_sector`` and ``_venue_states``.
    """

    _exchange: QComboBox
    _base: QComboBox
    _target: QComboBox
    _sector: str
    _filter_assets: Callable[[], None]
    _sector_changed: Callable[[], None]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Start with no grid, no page turned, no ``_sub_sector`` and every venue active."""
        super().__init__(*args, **kwargs)
        self._grid_pages: dict = {}
        self._grids: dict = {}
        self._sub_sector: Optional[QComboBox] = None
        self._venue_states: Optional[dict] = None

    def _build_grids(self, layout: QVBoxLayout) -> None:
        """Add one ``PickGrid`` per ``ASSET_GRIDS`` name to ``layout``."""
        for name in surface.ASSET_GRIDS:
            grid = PickGrid(name, self._on_grid_pick, self._on_grid_page)
            layout.addWidget(grid)
            self._grids[name] = grid

    @staticmethod
    def _combo_items(combo: Optional[QComboBox]) -> list:
        """Each ``[text, data]`` entry ``combo`` holds, none for no combo."""
        if combo is None:
            return []
        return [[combo.itemText(at), combo.itemData(at)] for at in range(combo.count())]

    def _refill_sub_sector(self) -> None:
        """Lay ``sub_sector_items`` of ``_sector`` into the hidden ``_sub_sector``, opened on ``opening_sub_sector_index``."""
        items = surface.sub_sector_items(self._sector)
        if not items:
            self._sub_sector = None
            return
        box = self._sub_sector
        if box is None:
            box = QComboBox()
            box.setVisible(False)
            box.currentIndexChanged.connect(lambda _at: self._filter_assets())
            self._sub_sector = box
        box.blockSignals(True)
        box.clear()
        for label, value in items:
            box.addItem(label, value)
        box.setCurrentIndex(surface.opening_sub_sector_index(self._sector))
        box.blockSignals(False)

    def _target_grid(self, tint: str) -> tuple:
        """The Target Asset entries from ``_target`` and the note it carries while it lists no market."""
        items = self._combo_items(self._target)
        if len(items) == 1 and not items[0][1]:
            return [], items[0][0]
        names = [str(one[0]) for one in items]
        return surface.target_grid_entries(names, names, [], tint), None

    def _draw_grids(self) -> None:
        """Draw every ``ASSET_GRIDS`` grid through ``asset_grid``; the Sub-sector grid only while ``_sub_sector`` holds one."""
        tint = acs.accent(self._sector)
        venue = str(self._exchange.currentData() or "")
        pages = self._grid_pages
        entries, note = self._target_grid(tint)
        grids = {
            surface.EXCHANGE_GRID: surface.asset_grid(
                surface.EXCHANGE_GRID,
                surface.exchange_grid_entries(
                    self._combo_items(self._exchange), self._venue_states
                ),
                self._exchange.currentIndex(),
                pages.get(surface.EXCHANGE_GRID),
                sds.venue_state_colour(sds.VENUE_STATE_VALIDATED),
            ),
            surface.SECTOR_GRID: surface.asset_grid(
                surface.SECTOR_GRID,
                surface.sector_grid_entries(venue, self._sector),
                self._sector,
                pages.get(surface.SECTOR_GRID),
                tint,
            ),
            surface.BASE_GRID: surface.asset_grid(
                surface.BASE_GRID,
                surface.listed_grid_entries(
                    self._combo_items(self._base), tint, surface.BASE_GRID_TOOLTIP
                ),
                self._base.currentIndex(),
                pages.get(surface.BASE_GRID),
                tint,
            ),
            surface.TARGET_GRID: surface.asset_grid(
                surface.TARGET_GRID,
                entries,
                self._target.currentIndex(),
                pages.get(surface.TARGET_GRID),
                tint,
                note if venue else surface.NO_VENUE_REASON,
            ),
        }
        if self._sub_sector is not None:
            grids[surface.GROUP_GRID] = surface.asset_grid(
                surface.GROUP_GRID,
                surface.listed_grid_entries(
                    self._combo_items(self._sub_sector),
                    tint,
                    surface.SUB_SECTOR_TOOLTIP,
                ),
                self._sub_sector.currentIndex(),
                pages.get(surface.GROUP_GRID),
                tint,
            )
        for name, widget in self._grids.items():
            grid = grids.get(name)
            widget.setVisible(grid is not None)
            if grid is not None:
                icons = self._target if name == surface.TARGET_GRID else None
                widget.show_grid(grid, icons)

    def _on_grid_pick(self, name: str, value: Any) -> None:
        """Move the hidden drop-down ``name`` draws from to ``value``, or ``_set_sector`` for the Sector grid, then ``_draw_grids``."""
        if name == surface.SECTOR_GRID:
            self._set_sector(str(value))
        elif name == surface.EXCHANGE_GRID:
            self._exchange.setCurrentIndex(int(value))
        elif name == surface.GROUP_GRID and self._sub_sector is not None:
            self._sub_sector.setCurrentIndex(int(value))
        elif name == surface.BASE_GRID:
            self._base.setCurrentIndex(int(value))
        elif name == surface.TARGET_GRID:
            self._target.setCurrentIndex(int(value))
            picked = getattr(self, "read_picked", None)
            if callable(picked):
                picked()
        self._draw_grids()

    def _on_grid_page(self, name: str, page: int) -> None:
        """Show page ``page`` of grid ``name``."""
        self._grid_pages[name] = int(page)
        self._draw_grids()

    def _set_sector(self, sector: str) -> None:
        """Move the page to ``sector``: its Sub-sector entries, then ``_sector_changed``."""
        if not sector or sector == self._sector:
            return
        self._sector = sector
        self._refill_sub_sector()
        for name in (surface.GROUP_GRID, surface.BASE_GRID, surface.TARGET_GRID):
            self._grid_pages.pop(name, None)
        self._sector_changed()

    def _venue_states_changed(self, states: dict) -> None:
        """Take ``states`` and move ``_exchange`` to an active venue once the active set moves."""
        items = self._combo_items(self._exchange)
        if active_venues(items, states) == active_venues(items, self._venue_states):
            return
        self._venue_states = states
        at = surface.active_index(items, self._exchange.currentIndex(), states)
        if at != self._exchange.currentIndex():
            self._exchange.setCurrentIndex(at)
        self._draw_grids()


class SectorModePage(QWizardPage):
    """The wizard's first page: each engine ``mode_offer`` gives the sector, ``variants_line`` under the Scrumming row, and ``mode_refusal``."""

    def __init__(self, sector: str, accessible_name: str, parent=None) -> None:
        """Lay out both engine rows for ``sector``, which ``offer`` lays out again for another sector."""
        super().__init__(parent)
        self.setAccessibleName(accessible_name)
        self.setTitle(surface.PAGE_TITLES[surface.MODE])
        self.setSubTitle(surface.PAGE_SUBTITLES[surface.MODE])
        layout = QVBoxLayout(self)
        self._scrumming = QRadioButton("")
        set_description(self._scrumming, BOT_WIZARD_DESCRIPTIONS["scrumming"])
        self._scrumming_note = QLabel(surface.LABEL_TEXTS["scrumming_description"])
        self._variants = QLabel("")
        self._variants.setObjectName("variants_line")
        self._extractor = QRadioButton("")
        set_description(self._extractor, BOT_WIZARD_DESCRIPTIONS["extractor"])
        self._extractor_note = QLabel(surface.LABEL_TEXTS["extractor_description"])
        self._refusal = QLabel("")
        self._refusal.setObjectName("mode_refusal")
        for note in (self._scrumming_note, self._variants, self._extractor_note):
            note.setWordWrap(True)
            note.setProperty("muted", True)
        self._refusal.setWordWrap(True)
        for one in (
            self._scrumming,
            self._scrumming_note,
            self._variants,
            self._extractor,
            self._extractor_note,
            self._refusal,
        ):
            layout.addWidget(one)
        layout.addStretch()
        self._sector = surface.normalise_sector(sector)
        self._offer: dict = {}
        self.offer(sector)

    def offer(self, sector: str) -> None:
        """Lay the rows out for ``sector`` through ``mode_offer``, ``variants_line`` and ``mode_refusal``, keeping an offered pick."""
        self._sector = surface.normalise_sector(sector)
        self._offer = surface.mode_offer(self._sector)
        scrum_text = self._offer[surface.SCRUMMING_MODE]
        ext_text = self._offer[surface.EXTRACTOR_MODE]
        kept_extractor = self._extractor.isChecked() and bool(ext_text)
        self._scrumming.setText(scrum_text)
        self._extractor.setText(ext_text)
        for one in (self._scrumming, self._scrumming_note):
            one.setVisible(bool(scrum_text))
        for one in (self._extractor, self._extractor_note):
            one.setVisible(bool(ext_text))
        self._variants.setText(surface.variants_line(self._sector))
        self._variants.setVisible(bool(self._variants.text()))
        self._refusal.setText(surface.mode_refusal(self._sector))
        self._refusal.setVisible(bool(self._refusal.text()))
        self._extractor.setChecked(
            kept_extractor or (bool(ext_text) and not scrum_text)
        )
        self._scrumming.setChecked(bool(scrum_text) and not self._extractor.isChecked())
        self.completeChanged.emit()

    def is_grid(self) -> bool:
        """``GRID_IS_SELECTABLE``: grid trading cannot be picked."""
        return surface.GRID_IS_SELECTABLE

    def variant(self) -> str:
        """The Scrumming variant ``_offer`` holds, empty where it offers none."""
        return self._offer[surface.SCRUMMING_MODE]

    def offers_an_engine(self) -> bool:
        """True while ``_offer`` holds at least one engine for ``_sector``."""
        return any(self._offer.values())

    def isComplete(self) -> bool:
        """False while ``offers_an_engine`` reads False, so Next refuses a page carrying only ``_refusal``."""
        return self.offers_an_engine()

    def is_extractor(self) -> bool:
        """True while the ``_extractor`` radio is picked."""
        return self._extractor.isChecked()
