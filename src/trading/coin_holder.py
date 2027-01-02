"""One running bot per coin on each exchange: ``running_holder`` names the bot that already runs a bot's coin.

Live's window, the Paper and Simulator fleet sources and bot managers, and the
Extractor's pair choice ask ``running_holder`` before they make, start or rank.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from .container.config import LIVE_FLEET_STATES, BotMode, BotState

#: Every state but the two the Start command takes; a bot in one of them runs its coin.
HOLDING_STATES = frozenset(
    state.value for state in BotState if state not in LIVE_FLEET_STATES["start"]
)
PAIR_SEPARATORS = ("/", "-")
SCRUMMING = BotMode.SCRUMMING.value
EXTRACTOR = BotMode.EXTRACTOR.value

CREATE_BOT_PATH = "Create Bot"
FLEET_PATH = "+Fleet"
ADOPT_PATH = "Adopt"
LOAD_LIVE_FLEET_PATH = "Load Live Fleet"
PUSH_TO_PAPER_PATH = "Push to Paper"
PUSH_TO_SIM_PATH = "Push to Sim"
IMPORT_LIVE_FLEET_PATH = "Import Live Fleet"
GENERATE_FROM_YTD_PATH = "Generate From YTD"
START_RUN_PATH = "Start Run"
PUSH_TO_BACK_TEST_PATH = "Push to Back Test"
START_PATH = "Start"
RESTART_PATH = "Restart"
START_ALL_PATH = "Start All"
RESTART_ALL_PATH = "Restart All"
ROUTED_PATH_FORMAT = "{path} from {route}"

REFUSED_FORMAT = (
    "{path} refused {market} on {exchange}: {held_market} already runs on "
    "{exchange} as bot {held_id}."
)
PAIR_PASSED_FORMAT = (
    "Extractor {bot_id} passes over {pair}: {held_market} already runs on "
    "{exchange} as bot {held_id}."
)


class CoinHeld(ValueError):
    """Raised by a make or a start that ``running_holder`` refuses; its text is the ``refusal_line``."""


@dataclass(frozen=True)
class CoinBot:
    """One bot as ``running_holder`` reads it: id, exchange, kind, coin, market and whether it runs."""

    bot_id: str
    exchange_id: str
    mode: str
    coin: str
    market: str
    is_running: bool


def _plain(value: Any) -> str:
    """``value``'s enum value or text, stripped and lower-cased."""
    return str(getattr(value, "value", value) or "").strip().lower()


def _own(bot: Any, name: str) -> Any:
    """``name`` read off ``bot`` itself, or out of a mapping ``bot``."""
    if isinstance(bot, Mapping):
        return bot.get(name)
    return getattr(bot, name, None)


def _setting(bot: Any, name: str) -> Any:
    """``name`` read off ``bot.config`` where the config holds it, else off ``bot`` itself."""
    config = None if isinstance(bot, Mapping) else getattr(bot, "config", None)
    if config is not None and hasattr(config, name):
        return getattr(config, name)
    return _own(bot, name)


def pair_coin(symbol: Any) -> str:
    """The base of a ``BASE/QUOTE`` or ``BASE-QUOTE`` market, upper-cased."""
    text = str(symbol or "").strip().upper()
    for separator in PAIR_SEPARATORS:
        text = text.split(separator, 1)[0]
    return text


def coin_bot(bot: Any) -> CoinBot:
    """``bot`` as a ``CoinBot``: a Live bot, a paper or Simulator bot, or a wizard's settings mapping.

    A Scrumming bot's coin is its target asset, else its market's base; an Extractor's coin is its base currency.
    """
    if isinstance(bot, CoinBot):
        return bot
    mode = _plain(_setting(bot, "mode")) or SCRUMMING
    market = str(_setting(bot, "symbol") or "")
    if mode == EXTRACTOR:
        coin = str(_setting(bot, "base_currency") or "")
    else:
        coin = str(_setting(bot, "target_asset") or "") or pair_coin(market)
    coin = coin.strip().upper()
    state = _plain(_own(bot, "state"))
    return CoinBot(
        bot_id=str(_own(bot, "bot_id") or ""),
        exchange_id=_plain(_setting(bot, "exchange_id")),
        mode=mode,
        coin=coin,
        market=market or coin,
        is_running=state in HOLDING_STATES or _own(bot, "start_pending") is True,
    )


def running_holder(fleet: Iterable[Any], bot: Any) -> Optional[CoinBot]:
    """The first bot of ``fleet``, other than ``bot``, that runs ``bot``'s coin on its exchange and kind; None when none does."""
    seat = coin_bot(bot)
    if not seat.coin or not seat.exchange_id:
        return None
    wanted = (seat.exchange_id, seat.mode, seat.coin)
    for one in fleet:
        held = coin_bot(one)
        if (
            held.is_running
            and held.bot_id != seat.bot_id
            and (held.exchange_id, held.mode, held.coin) == wanted
        ):
            return held
    return None


def split_starts(fleet: Iterable[Any], starting: Sequence[Any]) -> tuple[list, list]:
    """``starting`` split into the bots that start together, in their order, and ``(bot, holder)`` for each refused one.

    Running bots of ``starting`` are read first, each against the ``fleet`` bots outside ``starting`` and the bots kept before it.
    """
    starting_ids = {coin_bot(one).bot_id for one in starting}
    held = [coin_bot(one) for one in fleet]
    held = [one for one in held if one.bot_id not in starting_ids]
    kept_ids: set[int] = set()
    refused: list = []
    for one in sorted(starting, key=lambda bot: not coin_bot(bot).is_running):
        holder = running_holder(held, one)
        if holder is None:
            kept_ids.add(id(one))
            held.append(replace(coin_bot(one), is_running=True))
        else:
            refused.append((one, holder))
    return [one for one in starting if id(one) in kept_ids], refused


def refusal_line(path: str, bot: Any, holder: CoinBot) -> str:
    """``REFUSED_FORMAT`` naming ``path``, ``bot``'s market and exchange, and ``holder``'s market and id."""
    seat = coin_bot(bot)
    return REFUSED_FORMAT.format(
        path=path,
        market=seat.market,
        exchange=seat.exchange_id.capitalize(),
        held_market=holder.market,
        held_id=holder.bot_id,
    )


def fleet_bots(manager: Any) -> list:
    """Every bot a ``BotManager`` holds in its ``_bots`` registry; empty for no manager."""
    return list((getattr(manager, "_bots", None) or {}).values())


def pair_holder(fleet: Iterable[Any], exchange_id: Any, pair: Any) -> Optional[CoinBot]:
    """The Scrumming bot of ``fleet`` that runs ``pair``'s base coin on ``exchange_id``; None when none does."""
    asked = CoinBot(
        "", _plain(exchange_id), SCRUMMING, pair_coin(pair), str(pair), False
    )
    return running_holder(fleet, asked)
