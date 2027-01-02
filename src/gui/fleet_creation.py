"""``FleetCreationMixin`` opens the "+Fleet" menu, and ``FleetBatch`` makes its bots one market at a time."""

from __future__ import annotations

import logging
from typing import Any, Callable, Optional

from ..exchange.timeframes import available_timeframes
from .main_tabs.bot_wizard_surface import API_WARNING_FORMAT
from .main_tabs.fleet_menu_surface import FleetMenuModel
from .venue_wait import ON_WAY_FORMAT, WAIT_ENDED_FORMAT, VenueWait

logger = logging.getLogger("acervator.gui")

BATCH_DOING = "New Fleet"
LOAD_DOING_FORMAT = "Market read for the fleet on {venue}"
CHECK_DOING_FORMAT = "Pre-flight check of {symbol}"
LOAD_FAILED_FORMAT = "the market read failed: {error}"
WARNED_SEPARATOR = "; "
MENU_CLOSED_ENDS_BATCH = "the menu closed"
REFUSED_LOG_FORMAT = "New Fleet on {venue}: {line}"
SUMMARY_LOG_FORMAT = "New Fleet on {venue}: {summary}"
SAVE_FAILED_LOG = (
    "New Fleet: the made bots were not saved now (%s: %s); the next save writes them"
)


def phantom_load_refusal(exchange_id: str, config: dict) -> str:
    """``API_WARNING_FORMAT`` while ``should_allow_new_phantom_set`` refuses ``config``'s phantoms, else empty."""
    chosen = config.get("phantom_timeframes") or []
    if not config.get("enable_phantoms") or not chosen:
        return ""
    try:
        from ..exchange.api_load_monitor import get_load_monitor

        allowed, reason = get_load_monitor().should_allow_new_phantom_set(
            exchange_id, len(chosen)
        )
    except Exception as exc:
        logger.debug("phantom load check unread for %s: %s", exchange_id, exc)
        return ""
    if allowed:
        return ""
    return API_WARNING_FORMAT.format(
        count=len(chosen), exchange=exchange_id, reason=reason
    )


class FleetBatch:
    """One Create press: ``load_venue`` once, then per market the wizard's checks, ``market_check`` and ``_create_from_config``."""

    def __init__(self, window: Any, menu: Any, markets: list, preset: Any) -> None:
        self.window = window
        self.menu = menu
        self.model: FleetMenuModel = menu.model
        self.markets = list(markets)
        self.preset = preset
        self.at = 0
        self.ended = False
        self.venue: Any = None
        self.wait: Optional[VenueWait] = None
        self.offered = available_timeframes(self.model.exchange_id)

    @property
    def on_way(self) -> bool:
        """True from ``start`` until ``_finish`` runs."""
        return not self.ended

    def on_way_line(self) -> str:
        """``ON_WAY_FORMAT`` naming ``BATCH_DOING`` and the venue."""
        return ON_WAY_FORMAT.format(doing=BATCH_DOING, venue=self.model.exchange_name)

    def ended_line(self, reason: str) -> str:
        """``WAIT_ENDED_FORMAT`` naming ``reason`` and the model's ``SUMMARY_FORMAT`` status."""
        line = WAIT_ENDED_FORMAT.format(
            doing=BATCH_DOING, venue=self.model.exchange_name, reason=reason
        )
        return f"{line} {self.model.status}"

    def start(self) -> None:
        """Run ``load_venue`` through ``VenueWait``; ``_loaded`` then walks the markets."""
        from .preflight_check import load_venue

        exchange_id = self.model.exchange_id
        self._ask(
            LOAD_DOING_FORMAT.format(venue=self.model.exchange_name),
            lambda: load_venue(exchange_id),
            self._loaded,
            self._load_failed,
        )

    def _ask(
        self,
        doing: str,
        call: Callable[[], Any],
        done: Callable[[Any], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        self.wait = VenueWait(
            self.window, self.model.exchange_name, doing, call, done, failed, self._tell
        )
        self.wait.start()

    def _tell(self, line: str) -> None:
        self.window.statusBar().showMessage(line)

    def _loaded(self, venue: Any) -> None:
        self.venue = venue
        self._next()

    def _load_failed(self, exc: BaseException) -> None:
        reason = LOAD_FAILED_FORMAT.format(error=f"{type(exc).__name__}: {exc}")
        while self.at < len(self.markets):
            self._refuse(self.markets[self.at], reason)
        self._finish()

    def _next(self) -> None:
        """Run the next market's checks, or ``_finish`` once every market is named."""
        from ..trading.coin_holder import FLEET_PATH
        from .preflight_check import market_check

        while not self.ended and self.at < len(self.markets):
            market = self.markets[self.at]
            refusal = self.model.market_refusal(market, self.preset)
            config: dict = {}
            if not refusal:
                config = self.model.bot_config(market, self.preset, self.offered)
                refusal = phantom_load_refusal(self.model.exchange_id, config)
            if not refusal:
                refusal = self.window._coin_held(config, FLEET_PATH)
            if refusal:
                self._refuse(market, refusal)
                continue
            venue = self.venue
            target = float(config["target_balance"])
            symbol = market["symbol"]
            self._ask(
                CHECK_DOING_FORMAT.format(symbol=symbol),
                lambda held=venue, named=symbol, figure=target: market_check(
                    held, named, figure
                ),
                lambda result, held=market, made=config: self._checked(
                    held, made, result
                ),
                lambda exc, held=market: self._check_failed(held, exc),
            )
            return
        if not self.ended:
            self._finish()

    def _checked(self, market: dict, config: dict, result: Any) -> None:
        if self.ended:
            return
        if not result.success:
            self._refuse(market, result.message)
        elif result.warnings:
            self._refuse(market, WARNED_SEPARATOR.join(result.warnings))
        else:
            from ..exchange.api_logger import get_api_log
            from ..trading.coin_holder import FLEET_PATH

            bot_id, refusal = self.window._create_from_config(
                config, self.model.exchange_id, get_api_log(), FLEET_PATH
            )
            if bot_id:
                self.model.record_made(market, bot_id)
                self.at += 1
            else:
                self._refuse(market, refusal)
        self.menu.redraw()
        self._next()

    def _check_failed(self, market: dict, exc: BaseException) -> None:
        if self.ended:
            return
        self._refuse(market, f"{type(exc).__name__}: {exc}")
        self.menu.redraw()
        self._next()

    def _refuse(self, market: dict, reason: str) -> None:
        self.model.record_refused(market, reason)
        self.window._status_log.log(
            REFUSED_LOG_FORMAT.format(
                venue=self.model.exchange_name, line=self.model.outcome_lines[-1]
            ),
            "warning",
        )
        self.at += 1

    def end(self, reason: str = MENU_CLOSED_ENDS_BATCH) -> None:
        """Stop the batch, naming each market not reached with ``NOT_REACHED_FORMAT`` and ``reason``."""
        from .main_tabs.fleet_menu_surface import NOT_REACHED_FORMAT

        if self.ended:
            return
        if self.wait is not None:
            self.wait.end()
        while self.at < len(self.markets):
            self._refuse(
                self.markets[self.at], NOT_REACHED_FORMAT.format(reason=reason)
            )
        self._finish()

    def _finish(self) -> None:
        """Write the ``SUMMARY_FORMAT`` line and save the fleet once when ``made`` holds a bot."""
        self.ended = True
        self.model.finish()
        if self.model.made:
            try:
                self.window._bot_manager.save_all_state()
            except Exception as exc:
                logger.warning(SAVE_FAILED_LOG, type(exc).__name__, exc)
        self.window._status_log.log(
            SUMMARY_LOG_FORMAT.format(
                venue=self.model.exchange_name, summary=self.model.status
            ),
            "info",
        )
        self.menu.redraw()


class FleetCreationMixin:
    """``MainWindow``'s "+Fleet" press: ``_create_fleet`` opens the menu, and Create runs ``FleetBatch``."""

    _bot_manager: Any
    _settings: Any
    _status_log: Any
    _fleet_batch: Optional[FleetBatch]
    _refuse_while_sealed: Callable[..., bool]
    _held_preflight: Callable[[], Any]
    _matching_exchanges: Callable[[], list]

    def _create_fleet(self, exchange_id: str = "") -> None:
        """Run the three window checks ``_create_bot`` runs, then open the fleet menu on ``exchange_id``."""
        from .main_window import NO_MATCHING_VENUE_LOG

        if self._refuse_while_sealed(exchange_id):
            return
        waiting = self._held_preflight()
        if waiting is not None:
            self._status_log.log(waiting.on_way_line(), "warning")
            return
        venue = next(
            (
                one
                for one in self._matching_exchanges()
                if one.get("exchange_id", "") == exchange_id
            ),
            None,
        )
        if venue is None:
            self._status_log.log(NO_MATCHING_VENUE_LOG, "warning")
            return
        self._fleet_menu(venue).exec()

    def _fleet_menu(self, venue: dict) -> Any:
        """The ``FLEET_MENU`` dialog the running build draws over a fresh ``FleetMenuModel`` of ``venue``."""
        from ..trading.bot_presets import PresetStore
        from .main_tabs.asset_class_surface import normalise
        from .main_tabs.trading_tab_surface import exchange_display_name
        from .variant_surface import FLEET_MENU, surface_class

        store = PresetStore(fleet=self._bot_manager.loaded_records)
        model = FleetMenuModel(
            venue.get("exchange_id", ""),
            exchange_display_name(venue),
            normalise(getattr(self, "_asset_class", None)),
            defaults=self._settings.get_all() if self._settings else {},
            statuses=self._bot_manager.list_bots(),
            preset_names=store.names(),
        )
        try:
            menu_class = surface_class(FLEET_MENU)
        except Exception as exc:
            logger.warning("React fleet menu did not import, so Qt draws it: %s", exc)
            from .fleet_menu import FleetMenuDialog

            menu_class = FleetMenuDialog
        return menu_class(
            model,
            self,
            on_create=lambda menu: self._start_fleet_batch(menu, store),
            on_close=self._end_fleet_batch,
        )

    def _start_fleet_batch(self, menu: Any, store: Any) -> None:
        """Begin ``menu``'s batch with the Preset ``store`` reads, refusing while ``_held_preflight`` holds one."""
        if self._held_preflight() is not None:
            menu.redraw()
            return
        model = menu.model
        preset = store.read(model.preset_name())
        markets = model.begin()
        if markets:
            self._fleet_batch = FleetBatch(self, menu, markets, preset)
            self._fleet_batch.start()
        menu.redraw()

    def _end_fleet_batch(self, menu: Any) -> None:
        """End the batch ``menu`` started, if one is on its way."""
        held = getattr(self, "_fleet_batch", None)
        if held is not None and held.on_way and held.menu is menu:
            held.end(MENU_CLOSED_ENDS_BATCH)
