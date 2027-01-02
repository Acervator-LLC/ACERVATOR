"""Bot registry for BotManager: admission, removal, lookup and lineage queries."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Callable, Optional

from ..wallet_reservations import wallet_currency, wallet_key
from .config import BotState

if TYPE_CHECKING:
    from ..bot_container import BotContainer

logger = logging.getLogger("acervator.bot")


def resting_order_count(bot: Any) -> int:
    """``_resting_orders`` records plus each order of ``order_records`` of the ``_stack_tranches`` rungs ``bot`` holds at its venue."""
    from ..stack_math import order_records

    rungs = [
        row
        for rung in getattr(bot, "_stack_tranches", None) or ()
        for row in order_records(rung)
        if row.get("status") == "pending" and row.get("visible") and row.get("order_id")
    ]
    return len(bot._resting_orders) + len(rungs)


class BotRegistryMixin:
    """The ``_bots`` dict ``BotManager`` composes in, and every read of it."""

    # Annotations only; BotManager binds these at runtime and creates no attribute here.
    _boot_state_records: dict
    _bots: dict
    _bus: Any
    _connector: Any
    _data_pool: Any
    _dispatch_bootstrap: Callable[..., None]
    _restore_ledger: dict
    _smart_wire_mgr: Any
    _state_manager: Any

    def register(self, bot: BotContainer) -> tuple[bool, "Optional[str]"]:
        """Add ``bot`` to ``_bots`` and return ``(granted, refusal_reason)``.

        The bot claims its own capital on its first tick, through
        ``CapitalReservationMixin._crr``, so admission writes no claim. When
        ``_connector`` is already attached, ``_dispatch_bootstrap`` runs the
        bot's live pull so its holdings are not 0 until the first tick.
        """
        self._bots[bot.bot_id] = bot
        if hasattr(self, "_data_pool") and self._data_pool:
            bot._data_pool = self._data_pool
        # attach_bot fills _bot_refs; register_bot fills _ledgers, where the
        # wired_in and wired_out totals land.
        try:
            self._smart_wire_mgr.attach_bot(bot.bot_id, bot)
            if hasattr(bot, "set_smart_wire"):
                bot.set_smart_wire(self._smart_wire_mgr)
            try:
                _existing_ledgers = getattr(self._smart_wire_mgr, "_ledgers", {}) or {}
                if bot.bot_id not in _existing_ledgers:
                    _seed = float(getattr(bot.config, "target_balance", 0) or 0)
                    _asset = str(
                        getattr(bot.config, "target_asset", "")
                        or getattr(bot.config, "symbol", "")
                    )
                    self._smart_wire_mgr.register_bot(
                        bot.bot_id, _asset, seed_amount=_seed
                    )
            except Exception as _reg_exc:
                logger.warning(
                    "Bot %s SmartWire ledger register failed: %s", bot.bot_id, _reg_exc
                )
        except Exception as _sw_exc:
            logger.warning("Bot %s SmartWire attach failed: %s", bot.bot_id, _sw_exc)
        # set_bot_manager gives the bot the back-reference it needs to
        # attribute holdings per base currency.
        if hasattr(bot, "set_bot_manager"):
            try:
                bot.set_bot_manager(self)
            except Exception as _bm_exc:
                logger.warning("Bot %s set_bot_manager failed: %s", bot.bot_id, _bm_exc)
        # get_scout returns the process-wide MarketPairsScout, which lists
        # every pair trading the bot's target asset.
        if hasattr(bot, "set_market_pairs_scout"):
            try:
                from ...exchange.market_pairs_scout import get_scout

                bot.set_market_pairs_scout(get_scout())
            except Exception as _scout_exc:
                logger.warning(
                    "Bot %s set_market_pairs_scout failed: %s", bot.bot_id, _scout_exc
                )
        if self._connector:
            self._connector.add_scan_symbol(bot.config.symbol)
            logger.debug("Registered %s for trade history scanning", bot.config.symbol)
            if not getattr(bot, "exchange", None):
                try:
                    bot.exchange = self._connector
                except Exception as _attach_exc:
                    # A frozen bot record refuses the attribute write, and
                    # registration still succeeds.
                    logger.error(
                        "Bot %s would not accept the exchange connector "
                        "(%s). It has no connector and cannot trade "
                        "until one is attached.",
                        getattr(bot, "bot_id", "<unknown bot>"),
                        _attach_exc,
                    )
            if hasattr(bot, "bootstrap_exchange_state"):
                self._dispatch_bootstrap(bot, "register")
        self._bus.emit("bot.registered", bot_id=bot.bot_id)
        return True, None

    def unregister(self, bot_id: str) -> None:
        """Remove ``bot_id`` from ``_bots``, from disk, and from every linkage.

        The bot released its own claim in ``stop()``, through
        ``CapitalReservationMixin._release_capital_reservation``, and a claim
        that outlives it expires on heartbeat staleness.
        """
        # These two pops clear caches only; save_state reads the file, so
        # delete_bot below is what removes the record.
        self._restore_ledger.pop(str(bot_id), None)
        self._boot_state_records.pop(str(bot_id), None)
        if self._state_manager is not None:
            try:
                self._state_manager.delete_bot(str(bot_id))
            except Exception as exc:  # noqa: BLE001 - teardown continues
                logger.error(
                    "unregister(%s): disk delete failed (%s) — the record "
                    "remains on disk and will be carried forward",
                    bot_id,
                    exc,
                )
        bot = self._bots.pop(bot_id, None)
        if bot and self._connector:
            still_used = any(
                b.config.symbol == bot.config.symbol for b in self._bots.values()
            )
            if not still_used:
                self._connector.remove_scan_symbol(bot.config.symbol)
        # detach_bot drops the bot ref, its ledger, and every wire naming it
        # on either side.
        try:
            self._smart_wire_mgr.detach_bot(bot_id)
        except Exception as _sw_exc:
            logger.warning("Bot %s SmartWire detach failed: %s", bot_id, _sw_exc)
        self._bus.emit("bot.unregistered", bot_id=bot_id)

    def get_trade_history(self, symbol: str):
        """Return the connector's latest HistoryAnalysis for ``symbol``, else None."""
        if self._connector:
            return self._connector.get_history(symbol)
        return None

    def refresh_trade_history(self, symbol: str | None = None):
        """Rescan trade history for ``symbol``, or every registered symbol when None."""
        if self._connector:
            self._connector.refresh_history(symbol)
        else:
            logger.warning("refresh_trade_history: no connector attached")

    def get_bot(self, bot_id: str) -> Optional[BotContainer]:
        return self._bots.get(bot_id)

    def bots_on_symbol(self, exchange_id: object, symbol: object) -> list[BotContainer]:
        """Every registered bot whose ``config`` names ``exchange_id`` and ``symbol``, in
        registration order.
        """
        return [
            bot
            for bot in list(self._bots.values())
            if getattr(getattr(bot, "config", None), "exchange_id", None) == exchange_id
            and getattr(getattr(bot, "config", None), "symbol", None) == symbol
        ]

    def list_parent_bot_candidates_for_base_currency(
        self, base_currency: object, *, exchange_id: object
    ) -> list[tuple[str, BotContainer]]:
        """Return every ScrummingBot on this exchange holding this currency.

        The answer is ``(bot_id, bot)`` pairs in registration order, matched on
        ``config.target_asset`` and ``config.exchange_id``.
        ``find_parent_bot_for_base_currency`` derives its single answer from
        this list, and ``main_window`` reads the length to tell an empty list
        from several before it creates an Extractor. Matching strips spaces and
        ignores case; a non-string argument returns an empty list. Nothing is
        refused and nothing is logged here.
        """
        if not isinstance(base_currency, str):
            return []
        wanted = base_currency.strip().upper()
        if not wanted:
            return []
        # scrumming_bot imports bot_container, which imports this module, so a
        # top-level import would be circular.
        from ..scrumming_bot import ScrummingBot

        holders: list[tuple[str, BotContainer]] = []
        for bot_id, bot in self._bots.items():
            if not isinstance(bot, ScrummingBot):
                continue
            if (
                getattr(getattr(bot, "config", None), "exchange_id", None)
                != exchange_id
            ):
                continue
            held = getattr(getattr(bot, "config", None), "target_asset", "")
            if not isinstance(held, str):
                continue
            if held.strip().upper() == wanted:
                holders.append((bot_id, bot))
        return holders

    def find_parent_bot_for_base_currency(
        self, base_currency: Any, *, exchange_id: Any
    ) -> Optional[BotContainer]:
        """Return the one ScrummingBot that holds this currency, or None.

        ``ScrummingBot.apply_extractor_tranche_return`` raises that bot's
        target balance by an Extractor profit's dollar value, and this names the
        bot to call it on. ``exchange_id`` is keyword-only with no default, so a
        parent on another exchange is never matched. An empty ``holders`` list
        returns None. Two or more returns None and logs the refusal, because
        nothing here can tell which bot earned the return. An ExtractorBot is
        never a parent: it is not a ScrummingBot.
        """
        holders = self.list_parent_bot_candidates_for_base_currency(
            base_currency, exchange_id=exchange_id
        )
        wanted = (
            base_currency.strip().upper()
            if isinstance(base_currency, str)
            else base_currency
        )
        if len(holders) == 1:
            return holders[0][1]
        if len(holders) > 1:
            logger.warning(
                "extractor parent lookup REFUSED %s: %d Scrumming Bots "
                "hold it (%s). Returning nothing rather than guessing an "
                "owner — the returned base currency stays where it is.",
                wanted,
                len(holders),
                ", ".join(bid for bid, _ in holders),
            )
        return None

    def list_extractor_children_for_parent(
        self, parent: object
    ) -> list[tuple[str, object]]:
        """Return the ExtractorBots that spend this ScrummingBot's asset.

        The answer is ``(bot_id, bot)`` pairs sorted by bot id, so the listing
        does not reshuffle between reads. A bot is a child when it is an
        ExtractorBot on the same ``exchange_id`` whose ``base_currency`` is the
        parent's ``target_asset`` — the same match
        ``list_parent_bot_candidates_for_base_currency`` makes, read backwards.
        Several children are a valid answer and are not refused. Anything that
        is not a ScrummingBot with a text ``target_asset`` returns an empty
        list.
        """
        # scrumming_bot and extractor_bot both import bot_container, which
        # imports this module, so a top-level import would be circular.
        from ..scrumming_bot import ScrummingBot
        from ..extractor_bot import ExtractorBot

        if not isinstance(parent, ScrummingBot):
            return []
        p_cfg = getattr(parent, "config", None)
        held = getattr(p_cfg, "target_asset", "")
        if not isinstance(held, str):
            return []
        wanted = held.strip().upper()
        if not wanted:
            return []
        p_exchange = getattr(p_cfg, "exchange_id", None)
        children: list[tuple[str, object]] = []
        for bot_id, bot in self._bots.items():
            if not isinstance(bot, ExtractorBot):
                continue
            c_cfg = getattr(bot, "config", None)
            if getattr(c_cfg, "exchange_id", None) != p_exchange:
                continue
            spends = getattr(c_cfg, "base_currency", "")
            if not isinstance(spends, str):
                continue
            if spends.strip().upper() == wanted:
                children.append((bot_id, bot))
        children.sort(key=lambda pair: pair[0])
        return children

    def live_readings(self, start_s: float) -> list[tuple[str, str, Optional[float]]]:
        """Each ``BotState.RUNNING`` bot's id, ``wallet_key`` and ``realised_since`` of ``start_s``."""
        held = []
        for bot_id, bot in list(self._bots.items()):
            if getattr(bot, "state", None) != BotState.RUNNING:
                continue
            config = bot.config
            wallet = wallet_key(
                config.exchange_id,
                wallet_currency(config.symbol, config.base_currency),
            )
            held.append((str(bot_id), wallet, bot.realised_since(start_s)))
        return held

    def list_bots(self) -> list[dict]:
        """Return status snapshots for all registered bots."""
        return [bot.get_status() for bot in self._bots.values()]

    def loaded_records(self) -> list[dict]:
        """Each registered bot's ``get_full_state`` record, in registration
        order, the shape ``save_all_state`` writes."""
        return [bot.get_full_state() for bot in self._bots.values()]

    def list_bots_by_exchange(self, exchange_id: str) -> list[dict]:
        """Filter bots by exchange."""
        return [
            bot.get_status()
            for bot in self._bots.values()
            if bot.config.exchange_id == exchange_id
        ]

    def removal_statuses(self, exchange_id: str) -> list[dict]:
        """``list_bots_by_exchange``, reading ``starting`` on each bot ``start_pending`` marks."""
        return [
            (
                {**bot.get_status(), "state": "starting"}
                if getattr(bot, "start_pending", False)
                else bot.get_status()
            )
            for bot in self._bots.values()
            if bot.config.exchange_id == exchange_id
        ]

    def resting_orders_by_exchange(self, exchange_id: str) -> dict[str, int]:
        """Each bot on ``exchange_id`` with orders at the venue, with its ``resting_order_count``."""
        return {
            bot.bot_id: resting_order_count(bot)
            for bot in self._bots.values()
            if bot.config.exchange_id == exchange_id and resting_order_count(bot)
        }
