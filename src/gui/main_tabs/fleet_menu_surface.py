"""``FleetMenuModel`` holds the "+Fleet" menu's fields, matrix and batch outcomes, with no Qt import."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from .bot_wizard_surface import (
    BASE_COMBO_NAME,
    EXCHANGE_DISPLAY_KEY,
    EXCHANGE_ID_KEY,
    MARKET_BASE_KEY,
    MARKET_SYMBOL_KEY,
    NO_PAIRS_DATA,
    NUMBER_FIELDS,
    SCRUMMING_MODE,
    UNTRADEABLE_REFUSAL_FORMAT,
    BotWizardModel,
    is_higher_timeframe,
    market_name,
    mode_refusal,
    readable_list,
    stored_number,
    variant_offered,
    with_new_bot_weights,
)

METHOD = "fleet_menu.state"
LOGGER_NAME = "acervator.gui"

WINDOW_TITLE = "New Fleet"
ACCESSIBLE_DESCRIPTION = (
    "Creates one bot per checked target asset, each from one Preset."
)
MINIMUM_SIZE_PX = (640, 560)
OPENING_SIZE_PX = (900, 720)

BASE_LABEL = "Base Currency:"
TARGET_LABEL = "Target Balance:"
HEDGING_LABEL = "Hedging:"
PRESET_LABEL = "Preset:"
SHOW_TARGETED_TEXT = "Show targeted assets"
MATRIX_LABEL = "Target Assets:"
CREATE_TEXT = "Create"
CLOSE_TEXT = "Close"

BASE_TOOLTIP = "The money every bot of this batch funds its position in."
TARGET_TOOLTIP = "The Target Balance every bot of this batch starts with, in dollars."
HEDGING_TOOLTIP = (
    "Turns hedging on for every bot of this batch. "
    "Each bot's Hedge Balance is the Target Balance."
)
PRESET_TOOLTIP = "The named set of bot settings every bot of this batch starts with."
SHOW_TARGETED_TOOLTIP = "Lists the target assets a bot of the fleet already trades."
CREATE_TOOLTIP = "Makes one idle bot per checked target asset that passes every check."
CLOSE_TOOLTIP = "Closes the menu. A batch on its way makes no further bot."

#: The menu's fields in the order the screen draws them, top to bottom.
FIELD_ORDER = ("base", "target_balance", "hedging", "preset", "show_targeted", "matrix")
MATRIX_COLUMNS = 6
MATRIX_HEIGHT_PX = 320

TARGET_FORMAT = "{value:.2f}"
TARGET_REFUSED_FORMAT = "Target Balance takes a number from {low:,.0f} to {high:,.0f} dollars, not {entered!r}."
NO_CHECK_TEXT = "Check at least one target asset."
NO_PRESET_TEXT = "No Preset is saved, so no batch can be made."
RUNNING_TEXT = "A batch is on its way."
TARGETED_TIP_FORMAT = "A bot of the fleet already trades {asset}."
NO_ASSET_TEXT = ""

PRESET_UNREAD_FORMAT = "the Preset {name!r} cannot be read"
PRESET_NOT_SCRUMMING_FORMAT = (
    "the Preset {name!r} holds the {mode} mode, and the menu makes Scrumming bots"
)

CHECKING_FORMAT = "Checking {done} of {total} markets with {venue}."
MADE_FORMAT = "Made {asset}: bot {bot_id}."
REFUSED_FORMAT = "Refused {asset}: {reason}"
SUMMARY_FORMAT = "Made {made} of {total} bots."
NOT_REACHED_FORMAT = "the batch ended before this market: {reason}"

BASE_PARAM = "base_index"
TARGET_PARAM = "target_text"
HEDGING_PARAM = "hedging"
PRESET_PARAM = "preset_index"
SHOW_TARGETED_PARAM = "show_targeted"
CHECK_PARAM = "check"
CREATE_PARAM = "create"
CLOSE_PARAM = "close"
#: A press of one ``FleetMenuModel.extra_buttons`` entry, carrying its ``key``.
EXTRA_PARAM = "extra"

EXCHANGE_ID_PARAM = "exchange_id"
EXCHANGE_NAME_PARAM = "exchange_name"
SECTOR_PARAM = "sector"
STATUSES_PARAM = "statuses"
PRESETS_PARAM = "preset_names"
DEFAULTS_PARAM = "defaults"

ACTIONS = {
    "base_changed": BASE_PARAM,
    "target_edited": TARGET_PARAM,
    "hedging_toggled": HEDGING_PARAM,
    "preset_changed": PRESET_PARAM,
    "show_targeted_toggled": SHOW_TARGETED_PARAM,
    "asset_toggled": CHECK_PARAM,
    "create_clicked": CREATE_PARAM,
    "close_clicked": CLOSE_PARAM,
}

OUTCOME_OPEN = "open"
OUTCOME_CREATE = "create"
OUTCOME_CLOSED = "closed"

EXTRACTOR_ASSET = "*"
SYMBOL_SEPARATOR = "/"
MODE_KEY = "mode"
SYMBOL_KEY = "symbol"


def traded_assets(statuses: Any) -> frozenset:
    """Each target asset a Scrumming status in ``statuses`` names through its ``SYMBOL_KEY``."""
    found = set()
    for status in readable_list(statuses) or []:
        if not isinstance(status, dict) or status.get(MODE_KEY) != SCRUMMING_MODE:
            continue
        symbol = status.get(SYMBOL_KEY)
        if type(symbol) is not str:
            continue
        asset = symbol.partition(SYMBOL_SEPARATOR)[0].strip().upper()
        if asset and asset != EXTRACTOR_ASSET:
            found.add(asset)
    return frozenset(found)


def entered_figure(text: Any) -> Optional[float]:
    """The Target Balance ``text`` names, admitted by ``stored_number`` over ``NUMBER_FIELDS``, else None."""
    if type(text) is not str:
        return None
    try:
        typed = float(text.strip())
    except ValueError:
        return None
    return stored_number(typed, NUMBER_FIELDS["target_balance"])


def phantom_kept(timeframes: Any, ta_timeframe: str, offered: Iterable[str]) -> list:
    """Each of ``timeframes`` the wizard keeps: above ``ta_timeframe`` through ``is_higher_timeframe`` and in ``offered``."""
    served = set(offered)
    return [
        one
        for one in readable_list(timeframes) or []
        if one in served and is_higher_timeframe(one, ta_timeframe)
    ]


class FleetMenuModel:
    """The "+Fleet" menu for one venue and sector, its matrix read from ``BotWizardModel.filter_assets``."""

    def __init__(
        self,
        exchange_id: str,
        exchange_name: str = "",
        sector: Any = "",
        defaults: Any = None,
        statuses: Any = None,
        preset_names: Any = None,
        markets: Any = None,
        extra_buttons: Any = None,
    ) -> None:
        self.extra_buttons = [dict(one) for one in readable_list(extra_buttons) or []]
        self.extra_asks: list = []
        self.exchange_id = str(exchange_id or "")
        self.exchange_name = str(exchange_name or self.exchange_id.capitalize())
        venue = {
            EXCHANGE_ID_KEY: self.exchange_id,
            EXCHANGE_DISPLAY_KEY: self.exchange_name,
        }
        self.wizard = BotWizardModel(
            exchanges=[venue], defaults=defaults, markets=markets, sector=sector
        )
        self.sector = self.wizard.sector
        self.traded = traded_assets(statuses)
        self.preset_names = [str(one) for one in readable_list(preset_names) or []]
        self.preset_index = 0
        held = self.wizard.numbers["target_balance"]
        refused = "target_balance" in self.wizard.refused
        self.target_text = "" if refused else TARGET_FORMAT.format(value=held)
        self.hedging = True
        self.show_targeted = False
        self.checked: set = set()
        self.running = False
        self.outcome = OUTCOME_OPEN
        self.status = ""
        self.outcome_lines: list = []
        self.made: list = []
        self.refused: list = []
        self.batch: list = []

    def base_labels(self) -> list:
        """Each Base Currency ``BotWizardModel.base_items`` offers, in its order."""
        return [label for label, _data in self.wizard.base_items]

    def base_index(self) -> int:
        """The position of the Base Currency the menu shows."""
        return int(self.wizard.combo_indexes[BASE_COMBO_NAME])

    def base_currency(self) -> str:
        """The Base Currency the menu shows, upper-cased as ``asset_config`` reads it."""
        return self.wizard.combo_text(BASE_COMBO_NAME).strip().upper()

    def listed(self) -> list:
        """Each market ``BotWizardModel.filter_assets`` lists under the Base Currency, keyed by symbol."""
        entries = []
        wizard = self.wizard
        for at, (_label, asset) in enumerate(wizard.target_items):
            if asset == NO_PAIRS_DATA:
                continue
            symbol = wizard.target_symbols[at]
            named = market_name({MARKET_SYMBOL_KEY: symbol, MARKET_BASE_KEY: asset})
            entries.append(
                {
                    "symbol": symbol,
                    "asset": asset,
                    "label": named,
                    "reason": wizard.target_reasons[at],
                    "targeted": str(asset).upper() in self.traded,
                }
            )
        return entries

    def shown(self) -> list:
        """The ``listed`` markets the matrix draws: untargeted ones, or all with ``show_targeted``."""
        return [
            one for one in self.listed() if self.show_targeted or not one["targeted"]
        ]

    def empty_text(self) -> str:
        """The wizard's no-market line while ``listed`` holds nothing, else empty."""
        for _label, asset in self.wizard.target_items:
            if asset != NO_PAIRS_DATA:
                return NO_ASSET_TEXT
        return (
            self.wizard.target_items[0][0]
            if self.wizard.target_items
            else NO_ASSET_TEXT
        )

    def _keep_shown_checks(self) -> None:
        """Drop each check ``shown`` no longer draws, so ``checked`` never holds a hidden market."""
        self.checked &= {one["symbol"] for one in self.shown()}

    def set_base_index(self, value: Any) -> None:
        """Pick one Base Currency, refilling the matrix through ``BotWizardModel.set_combo_index``."""
        if self.running:
            return
        self.wizard.set_combo_index(BASE_COMBO_NAME, value)
        self._keep_shown_checks()

    def set_target_text(self, value: Any) -> None:
        """Hold the Target Balance entry's ``value`` as typed."""
        if self.running:
            return
        self.target_text = value if type(value) is str else ""

    def set_hedging(self, value: Any) -> None:
        """Tick or clear ``hedging`` to ``value``, a bool, while no batch runs."""
        if self.running or type(value) is not bool:
            return
        self.hedging = value

    def set_preset_index(self, value: Any) -> None:
        """Pick one of ``preset_names`` by position."""
        if self.running or type(value) is not int:
            return
        if 0 <= value < len(self.preset_names):
            self.preset_index = value

    def set_show_targeted(self, value: Any) -> None:
        """Tick or clear ``show_targeted``, dropping checks the matrix then hides."""
        if self.running:
            return
        self.show_targeted = value is True
        self._keep_shown_checks()

    def set_checked(self, symbol: Any, value: Any) -> None:
        """Tick or clear the matrix box of ``symbol`` while ``shown`` draws it."""
        if self.running:
            return
        if symbol not in {one["symbol"] for one in self.shown()}:
            return
        if value is True:
            self.checked.add(symbol)
        else:
            self.checked.discard(symbol)

    def preset_name(self) -> str:
        """The Preset the drop-down shows, empty while ``preset_names`` holds none."""
        if 0 <= self.preset_index < len(self.preset_names):
            return self.preset_names[self.preset_index]
        return ""

    def target_balance(self) -> Optional[float]:
        """The Target Balance ``entered_figure`` admits from ``target_text``."""
        return entered_figure(self.target_text)

    def target_refusal(self) -> str:
        """``TARGET_REFUSED_FORMAT`` while ``target_balance`` admits nothing, else empty."""
        if self.target_balance() is not None:
            return ""
        spec = NUMBER_FIELDS["target_balance"]
        return TARGET_REFUSED_FORMAT.format(
            low=spec["minimum"], high=spec["maximum"], entered=self.target_text
        )

    def checked_markets(self) -> list:
        """The ``shown`` markets ``checked`` holds, in the matrix's order."""
        return [one for one in self.shown() if one["symbol"] in self.checked]

    def create_refusal(self) -> str:
        """Why Create makes nothing now, empty while a batch may start."""
        if self.running:
            return RUNNING_TEXT
        if not self.preset_name():
            return NO_PRESET_TEXT
        refused = self.target_refusal()
        if refused:
            return refused
        if not self.checked_markets():
            return NO_CHECK_TEXT
        return ""

    def market_refusal(self, market: dict, preset: Any) -> str:
        """Why the wizard refuses ``market`` under ``preset`` before any venue call, empty when it does not."""
        if preset is None:
            return PRESET_UNREAD_FORMAT.format(name=self.preset_name())
        mode = preset.settings.get(MODE_KEY)
        if mode != SCRUMMING_MODE:
            return PRESET_NOT_SCRUMMING_FORMAT.format(name=preset.name, mode=mode)
        if not variant_offered(self.sector):
            return mode_refusal(self.sector)
        if market["reason"]:
            return UNTRADEABLE_REFUSAL_FORMAT.format(reason=market["reason"])
        return ""

    def bot_config(self, market: dict, preset: Any, offered: Iterable[str]) -> dict:
        """The wizard-shaped config for ``market``: ``preset`` settings under the menu's fields, then ``with_new_bot_weights``."""
        from ...exchange.timeframes import snapped_timeframe
        from ...trading.bot_presets import CONFIG_FIELDS, PHANTOM_FIELDS, plain

        settings = preset.settings
        config = {name: plain(settings[name]) for name in CONFIG_FIELDS}
        config.update({name: plain(settings[name]) for name in PHANTOM_FIELDS})
        target = self.target_balance()
        config.update(
            {
                MODE_KEY: SCRUMMING_MODE,
                "exchange_id": self.exchange_id,
                "base_currency": self.base_currency(),
                "target_asset": market["asset"],
                "symbol": market["symbol"],
                "asset_class": self.sector,
                "target_balance": target,
                "hedge_rebalance_active": self.hedging,
                "hedge_balance": target,
            }
        )
        ta = str(config["ta_timeframe"])
        held_ta = snapped_timeframe(self.exchange_id, ta) or ta
        config["phantom_timeframes"] = phantom_kept(
            config["phantom_timeframes"], held_ta, offered
        )
        if not self.takes_open_position_at(market, config):
            config.pop("whole_unit_opening_units", None)
        return with_new_bot_weights(config)

    def takes_open_position_at(self, market: dict, config: dict) -> bool:
        """``whole_unit_offered`` of ``picked_variant`` for ``market``'s row at ``config``'s Target Balance and interval."""
        from .bot_wizard_surface import picked_variant, row_rate, whole_unit_offered

        wizard = self.wizard
        symbols = wizard.target_symbols
        at = symbols.index(market["symbol"]) if market["symbol"] in symbols else -1

        def row_at(rows: list) -> Any:
            return rows[at] if 0 <= at < len(rows) else None

        return whole_unit_offered(
            picked_variant(
                row_at(wizard.target_rules),
                self.sector,
                row_at(wizard.target_prices),
                config.get("target_balance"),
                config.get("scrumming_interval_pct"),
                row_rate(row_at(wizard.target_rows) or {}),
            )
        )

    def begin(self) -> list:
        """Start a batch over ``checked_markets`` and answer them, or an empty list while ``create_refusal`` holds."""
        if self.create_refusal():
            return []
        self.batch = self.checked_markets()
        self.running = True
        self.outcome = OUTCOME_CREATE
        self.made = []
        self.refused = []
        self.outcome_lines = []
        self.tell_checking()
        return list(self.batch)

    def tell_checking(self) -> None:
        """Write ``CHECKING_FORMAT`` for the markets ``made`` and ``refused`` hold so far."""
        self.status = CHECKING_FORMAT.format(
            done=len(self.made) + len(self.refused),
            total=len(self.batch),
            venue=self.exchange_name,
        )

    def record_made(self, market: dict, bot_id: str) -> None:
        """Name ``market`` made as ``bot_id`` under ``MADE_FORMAT``, and add its asset to ``traded``."""
        self.made.append([market["symbol"], bot_id])
        self.traded = self.traded | {str(market["asset"]).upper()}
        self.outcome_lines.append(
            MADE_FORMAT.format(asset=market["label"], bot_id=bot_id)
        )
        self.tell_checking()

    def record_refused(self, market: dict, reason: str) -> None:
        """Name ``market`` refused with ``reason`` under ``REFUSED_FORMAT``."""
        self.refused.append([market["symbol"], reason])
        self.outcome_lines.append(
            REFUSED_FORMAT.format(asset=market["label"], reason=reason)
        )
        self.tell_checking()

    def finish(self) -> None:
        """End the batch, writing ``SUMMARY_FORMAT`` and dropping every check."""
        self.running = False
        self.status = SUMMARY_FORMAT.format(made=len(self.made), total=len(self.batch))
        self.checked = set()

    def close(self) -> None:
        """Mark the menu ``OUTCOME_CLOSED``."""
        self.outcome = OUTCOME_CLOSED


def build_view_model(model: FleetMenuModel) -> dict:
    """``model`` as the one serialisable payload both builds draw."""
    shown = model.shown()
    return {
        "method": METHOD,
        "window_title": WINDOW_TITLE,
        "accessible_description": ACCESSIBLE_DESCRIPTION,
        "exchange_id": model.exchange_id,
        "exchange_name": model.exchange_name,
        "sector": model.sector,
        "field_order": list(FIELD_ORDER),
        "labels": {
            "base": BASE_LABEL,
            "target_balance": TARGET_LABEL,
            "hedging": HEDGING_LABEL,
            "preset": PRESET_LABEL,
            "show_targeted": SHOW_TARGETED_TEXT,
            "matrix": MATRIX_LABEL,
        },
        "tooltips": {
            "base": BASE_TOOLTIP,
            "target_balance": TARGET_TOOLTIP,
            "hedging": HEDGING_TOOLTIP,
            "preset": PRESET_TOOLTIP,
            "show_targeted": SHOW_TARGETED_TOOLTIP,
            "create": CREATE_TOOLTIP,
            "close": CLOSE_TOOLTIP,
        },
        "base_items": model.base_labels(),
        "base_index": model.base_index(),
        "target_text": model.target_text,
        "target_refusal": model.target_refusal(),
        "hedging": model.hedging,
        "preset_names": list(model.preset_names),
        "preset_index": model.preset_index,
        "show_targeted": model.show_targeted,
        "matrix_columns": MATRIX_COLUMNS,
        "matrix_height_px": MATRIX_HEIGHT_PX,
        "matrix": [
            {
                "symbol": one["symbol"],
                "label": one["label"],
                "checked": one["symbol"] in model.checked,
                "targeted": one["targeted"],
                "tooltip": one["reason"]
                or (
                    TARGETED_TIP_FORMAT.format(asset=one["asset"])
                    if one["targeted"]
                    else ""
                ),
            }
            for one in shown
        ],
        "listed_count": len(model.listed()),
        "empty_text": model.empty_text(),
        "create_text": CREATE_TEXT,
        "close_text": CLOSE_TEXT,
        "extra_buttons": [dict(one) for one in model.extra_buttons],
        "create_refusal": model.create_refusal(),
        "running": model.running,
        "status": model.status,
        "outcome_lines": list(model.outcome_lines),
        "outcome": model.outcome,
        "minimum_size_px": list(MINIMUM_SIZE_PX),
        "opening_size_px": list(OPENING_SIZE_PX),
        "actions": dict(ACTIONS),
    }


def drive(model: FleetMenuModel, params: Any) -> dict:
    """Apply each ``ACTIONS`` field ``params`` names to ``model`` and answer ``build_view_model``."""
    asked = params if isinstance(params, dict) else {}
    if BASE_PARAM in asked:
        model.set_base_index(asked[BASE_PARAM])
    if TARGET_PARAM in asked:
        model.set_target_text(asked[TARGET_PARAM])
    if HEDGING_PARAM in asked:
        model.set_hedging(asked[HEDGING_PARAM])
    if PRESET_PARAM in asked:
        model.set_preset_index(asked[PRESET_PARAM])
    if SHOW_TARGETED_PARAM in asked:
        model.set_show_targeted(asked[SHOW_TARGETED_PARAM])
    toggled = readable_list(asked.get(CHECK_PARAM))
    if toggled is not None and len(toggled) == 2:
        model.set_checked(toggled[0], toggled[1])
    if asked.get(CLOSE_PARAM) is True:
        model.close()
    pressed = str(asked.get(EXTRA_PARAM) or "")
    if pressed and any(one.get("key") == pressed for one in model.extra_buttons):
        model.extra_asks.append(pressed)
    return build_view_model(model)


def build_model(params: Any) -> FleetMenuModel:
    """One ``FleetMenuModel`` from the venue, sector, statuses and Preset names ``params`` carries."""
    asked = params if isinstance(params, dict) else {}
    return FleetMenuModel(
        str(asked.get(EXCHANGE_ID_PARAM) or ""),
        str(asked.get(EXCHANGE_NAME_PARAM) or ""),
        asked.get(SECTOR_PARAM, ""),
        defaults=asked.get(DEFAULTS_PARAM),
        statuses=asked.get(STATUSES_PARAM),
        preset_names=asked.get(PRESETS_PARAM),
    )


def view_model(params: Any) -> dict:
    """Bridge handler: ``build_model`` from ``params``, then ``drive`` it with the same ``params``."""
    return drive(build_model(params), params)
