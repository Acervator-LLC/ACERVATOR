"""ata_spm.py -- the ATA-SPM run, phases one to three and eight.

``evaluate`` scans each ``Sector`` on its ticked timeframes and answers a
``SectorScan`` per sector. ``identify`` ranks every ``AssetVote`` the run cast,
and ``pull`` loads that chart with the ``IndicatorMessage`` rows confirming it.
``pull`` runs the live trade gates over that chart and renders a PNG under
``ata_post_paths`` only while ``ata_gate_scan.GateScan.would_fire`` answers
True, so a post carries a picture of a market Acervator would trade. ``agreement_for`` is phase eight: every
timeframe one call's asset voted on, and whether those votes agree.
"""

from __future__ import annotations

import logging
import re
import threading
from src.simulator.clone.bubble import clock_time as time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from ..core.signal_contract import emit as _pin_emit
from ..gui.native_chart import (
    Candle,
    ChartImage,
    overlays_for_voters,
    render_chart_png,
)
from . import ata_gate_scan, ata_post_paths
from .ata_gate_scan import (
    BAND_LOWER_KEY,
    BAND_MIDDLE_KEY,
    BAND_POSITION_KEY,
    BAND_UPPER_KEY,
)
from .indicators.bollinger import BollingerBands
from .indicators.types import (
    PERCENT_PER_RATIO_UNIT,
    Signal,
    SignalDirection,
    VotingSummary,
)
from .otd_math import minimum_opposing_trade_distance_pct_from_config
from .scrumming import sizing
from .ta_engine import VotingEngine

logger = logging.getLogger("acervator.ata_spm")

CLASS_CRYPTO = "crypto"
CLASS_STOCKS = "stocks"
CLASS_COMMODITIES = "commodities"
CLASS_FOREX = "forex"
CLASS_INDICES = "indices"

#: One sector over both of the venue's contract-form tabs, Futures and Perps.
CLASS_FUTURES_PERPS = "futures_perps"

#: Every major asset class that charts and takes TA.
ASSET_CLASSES = (
    CLASS_CRYPTO,
    CLASS_STOCKS,
    CLASS_COMMODITIES,
    CLASS_FOREX,
    CLASS_INDICES,
    CLASS_FUTURES_PERPS,
)

#: The classes ``SectorBoard.compute_all`` walks one Sub-sector at a time.
GROUP_WALK_CLASSES = (CLASS_STOCKS,)

#: What ``asset_class_named`` answers for a name no live or retired class holds.
NO_ASSET_CLASS = ""

#: The sector an option contract records under. ``ASSET_CLASSES`` omits it, so
#: no screen offers it and ``sector_variant`` names a variant
#: ``VARIANTS_BUILT`` lacks, which refuses the market rather than sizing it as
#: a perpetual.
CLASS_OPTIONS = "options"

#: A class name an earlier taxonomy drew for every futures contract. ISO 10962
#: sorts a future as one of six instrument categories, beside equities and
#: debt, so the class belongs to the underlying and the contract form rides on
#: the listing. ``ata_asset_maps.futures_placement`` reads each product's own
#: underlying and answers the class ``contract_class`` files it under.
RETIRED_CLASS_DERIVATIVES = "derivatives"


def contract_class(sector: Any) -> str:
    """The sector a contract product records under: ``CLASS_FUTURES_PERPS``
    where ``sector`` is ``CLASS_CRYPTO``, else ``sector``."""
    named = str(sector or "")
    return CLASS_FUTURES_PERPS if named == CLASS_CRYPTO else named


#: A class name an earlier taxonomy drew, and the live class now holding its
#: markets. The S&P GSCI makes energy and metals sectors of commodities, so a
#: held selection naming either still reaches the markets it named. A held
#: ``derivatives`` selection reaches the class ``contract_class`` files a
#: contract on a crypto underlying under, where the CDE products on a crypto
#: root sit.
RETIRED_CLASSES = {
    "metals": CLASS_COMMODITIES,
    "energy": CLASS_COMMODITIES,
    RETIRED_CLASS_DERIVATIVES: contract_class(CLASS_CRYPTO),
}

CRYPTO_TIMEFRAMES = ("5m", "1h", "1d", "1w")
SLOWER_TIMEFRAMES = ("1h", "1d", "1w", "1M")

SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60

#: The seconds one candle of the shortest timeframe each class scans covers.
#: An asset's rounds finish inside it or the chart already moved on.
SHORTEST_TIMEFRAME_SECONDS = {
    CRYPTO_TIMEFRAMES[0]: 5 * SECONDS_PER_MINUTE,
    SLOWER_TIMEFRAMES[0]: MINUTES_PER_HOUR * SECONDS_PER_MINUTE,
}

MIN_TIMEFRAMES_PER_ASSET = 1
NO_ROUND_MEASURED = 0.0
NO_CANDLES = 0

#: The candles one timeframe needs before ``_scan_timeframe`` votes on it.
MIN_CANDLES_TO_VOTE = ata_gate_scan.MIN_CANDLES_FOR_TA

#: The check-box wording for each timeframe key the engine reads.
TIMEFRAME_LABELS = {
    "5m": "5m",
    "1h": "1hr",
    "1d": "1d",
    "1w": "1wk",
    "1M": "1mnth",
}

DIRECTION_BULLISH = "bullish"
DIRECTION_BEARISH = "bearish"
DIRECTION_NEUTRAL = "neutral"

DIRECTION_NAMES = {
    SignalDirection.BULLISH: DIRECTION_BULLISH,
    SignalDirection.BEARISH: DIRECTION_BEARISH,
    SignalDirection.NEUTRAL: DIRECTION_NEUTRAL,
}

#: The voter that reads where the close sits between Bollinger's bands.
BAND_INDICATOR = "bollinger_bands"

MIDLINE_POSITION = 0.5
NO_BAND_VALUE = 0.0
NO_BARS = 0
NO_TIMESTAMP = 0.0

#: A cap of zero draws every confirming indicator, in a post and on its chart.
NO_INDICATOR_CAP = 0

#: One standardised message per confirming voter. The same condition reads
#: the same way in every run.
MESSAGE_FORMAT = "{label}: {reading}. Votes {direction} at {confidence}% confidence."
NO_READING_TEXT = "no reading published"

#: The only names a ``message_format`` may carry in braces.
MESSAGE_FORMAT_KEYS = ("label", "reading", "direction", "confidence")
MESSAGE_FORMAT_REFUSED_LOG = (
    "ATA-SPM message format refused, %s; the standard wording is used. Keys: %s"
)

#: Each voter's screen name, the ``Signal.details`` keys carrying the reading
#: its own direction is decided by, and the wording they are printed in.
#: ``value`` binds the first key, so a one-key row reads by that name.
READINGS: dict[str, tuple[str, tuple, str]] = {
    "bollinger_bands": (
        "Bollinger Bands",
        (BAND_POSITION_KEY,),
        "band position {value:.4f}",
    ),
    "vortex": ("Vortex", ("separation",), "VI+ less VI- at {value:+.4f}"),
    # The histogram is a price, so it prints significant figures, not decimals.
    "macd": ("MACD", ("histogram",), "histogram {value:+.8g}"),
    "stochastic_rsi": ("Stochastic RSI", ("k",), "%K at {value:.2f}"),
    "ichimoku": ("Ichimoku Cloud", ("price_vs_cloud",), "price {value} the cloud"),
    "volume": ("Volume", ("mfi",), "Money Flow Index {value:.1f}"),
    "slingshot": ("Slingshot", ("momentum",), "momentum {value:+.6f}"),
    "adx": (
        "ADX",
        ("di_plus", "di_minus", "adx"),
        "+DI {di_plus:.2f} against -DI {di_minus:.2f}, trend strength ADX {adx:.2f}",
    ),
    "supertrend": (
        "Supertrend",
        ("dist_pct",),
        "{value:+.3f}% from the Supertrend line",
    ),
    "zscore": (
        "Z-Score",
        ("z", "support_price", "resistance_price"),
        "z-score {z:+.3f}, predictive zone {support_price:g} to {resistance_price:g}",
    ),
    "kaufman_er": (
        "Kaufman Efficiency Ratio",
        ("er", "price_up"),
        "efficiency ratio {er:.4f}, close {price_up} the window open",
    ),
    "rsi": ("RSI", ("rsi",), "RSI {value:.2f}"),
}

#: The two words one boolean reading prints as, the true word first.
READING_WORDS = {"price_up": ("above", "below")}

PHASE_EVALUATE = "Phase 1 Evaluate"
PHASE_IDENTIFY = "Phase 2 Identify"
PHASE_PULL = "Phase 3 Pull"
PHASE_UNRUN = "No run yet"

SECTOR_LINE_FORMAT = "{sector} ({asset_class})"
SECTOR_META_FORMAT = "{assets} asset(s) · {votes} vote(s) · {calls} reversal call(s)"
MARKET_LINE_FORMAT = "{ticker} in {asset_class}"
MARKET_META_FORMAT = "1 market on {venue} · {votes} vote(s) · {hits} hit(s)"
#: One phase-one row per timeframe of a one-market scan: the candles read
#: and what the vote came to.
MARKET_TIMEFRAME_FORMAT = "{candles} candle(s) · {reading}"
#: What ``MARKET_META_FORMAT`` names for a market no configured venue lists.
NO_VENUE_NAME = "no venue"
MARKET_HIT_READING = "{direction} vote, hit"
MARKET_REFUSED_READING = "{direction} vote, refused by the gates"
MARKET_NO_VOTE_READING = "no vote"
VOLUME_LINE_FORMAT = "{asset_class} by volume"
MAP_ORDER_LINE_FORMAT = "{asset_class} in map order"
VOLUME_META_FORMAT = "{read} market(s) read · {hits} hit(s) · {stop}"
STOPPED_AT_TARGET_TEXT = "stopped at target"
SECTOR_EXHAUSTED_TEXT = "sector exhausted"
#: The order line a by-volume scan carries: what ordered the class, then the
#: markets read, first read first.
ORDER_LINE_FORMAT = "Order by {source}: {markets}"
ORDER_UNREAD_FORMAT = "{markets} ({unread} not read)"
ORDER_UNFIGURED_FORMAT = "{source}, {unfigured} with no figure last by name"
#: The sentence ``MarketOrder.source_line`` ends with: what the class declares
#: about being reached from home and about a wired venue.
ORDER_DEPLOY_FORMAT = "{source}. {deploy}"
#: The order line's tail naming the products the venue does not trade, once.
ORDER_DEAD_FORMAT = "{line}; {count} not trading, never fetched: {names}"
#: The order line's tail naming the products whose underlying no class holds,
#: so a product the venue lists is reported rather than guessed into a class.
ORDER_UNPLACED_FORMAT = (
    "{line}; {count} placed in no class, the record names a root no class "
    "holds: {names}"
)
MAP_ORDER_SOURCE_TEXT = "map order, no volume figure"
UNSTATED_ORDER_SOURCE_TEXT = "the order the source listed"
NO_MARKET_TEXT = "none"

#: The zone's line while a by-volume scan runs, redrawn after each market.
SCAN_PROGRESS_FORMAT = "Scanning {asset_class} · {read} of {total} · {hits} hit(s)"
#: The zone's line from the press until the market list is read.
SCAN_LISTING_FORMAT = "Scanning {asset_class} · reading the market list"
#: The same two lines while an all-sectors walk runs: the sector's place in
#: the walk beside its name, and ``hits`` counted over every sector so far.
SCAN_ALL_PROGRESS_FORMAT = (
    "Scanning {asset_class} ({at} of {sectors}) · {read} of {total} · {hits} hit(s)"
)
SCAN_ALL_LISTING_FORMAT = (
    "Scanning {asset_class} ({at} of {sectors}) · reading the market list"
)
NO_SECTORS_WALKED = 0
#: One line per market the walk read, drawn in the field as the scan runs.
SCAN_MARKET_LINE_FORMAT = "{symbol} · {timeframes} · {votes} vote(s) · {verdict}"
SCAN_MARKET_HIT_FORMAT = "hit on {labels}"
SCAN_MARKET_BLOCKED_FORMAT = "no hit: the gates blocked {names}"
#: The chain a vote of each direction fires: a bearish call folds, a bullish
#: call scrums; a neutral vote names every blocked gate of both.
VOTE_SIDES = {
    SignalDirection.BEARISH: ata_gate_scan.SIDE_FOLD,
    SignalDirection.BULLISH: ata_gate_scan.SIDE_SCRUM,
}
SCAN_MARKET_NO_VOTE_TEXT = "no hit: no vote"
SCAN_MARKET_UNREAD_TEXT = "no candles"
SCAN_LINE_JOIN = " "
#: What the Scan Now button reads, disabled, from the press to the end.
SCAN_BUSY_LABEL = "Scanning…"

#: The pin ``_scan_until_hits`` writes at each hit, through ``_pin_emit``.
HIT_PIN = "inspector.ata.hit"
#: The pin ``SectorBoard.compute`` writes once per press with text in the
#: field: the market the text named and its class, or the refusal.
TICKER_RESOLVED_PIN = "inspector.ata.ticker_resolved"

#: The hits an empty-field scan stops at until the operator sets a count.
DEFAULT_HITS_PER_SCAN = 3
#: A ``Sector`` carrying this reads its whole list and stops at no count.
NO_HIT_TARGET = 0
NO_MARKETS_READ = 0

#: The least gap Scan All keeps between two of its reads on one host: half of
#: the 10 requests a second Coinbase publishes for its public endpoints, and
#: 2 a second on Yahoo Finance, which publishes no limit.
EXCHANGE_PACE_S = 0.2
YAHOO_PACE_S = 0.5
#: The hold Scan All keeps on a host after it answers 429 with no
#: ``Retry-After``: Coinbase's window is one second, Yahoo names none.
EXCHANGE_RATE_LIMIT_WAIT_S = 10.0
YAHOO_RATE_LIMIT_WAIT_S = 60.0
#: What a refusal carries when the host answered 429: the status code the
#: public routes name, or the exception ccxt raises on the connector route.
RATE_LIMIT_MARKS = ("429", "RateLimitExceeded")
#: The ``Retry-After`` a refusal carries, as ``ra_fetcher.RETRY_AFTER_FORMAT`` writes it.
RETRY_AFTER_PATTERN = re.compile(r"retry after (\d+(?:\.\d+)?) s")
NO_HOLD_S = 0.0
TIMEFRAME_VOTE_FORMAT = (
    "{votes} vote(s), {unread} without candles, {short} under {floor} candles"
)
NO_TIMEFRAME_TEXT = "No timeframe ticked."
NO_ASSET_TEXT = "No asset source wired for {asset_class}."
TICKER_UNHELD_FORMAT = "No class lists ticker {ticker}. Pick one the field offers."
CLASS_MOVED_TEXT = (
    "ATA-SPM ticker {ticker} is listed under {placed}; the timeframe row moves "
    "from {chosen} to {placed}"
)
#: What an empty-field Scan Now or a Scan All says while no Sector button is lit.
NO_SECTOR_LIT_TEXT = "No Sector button is lit. Light one to scan it."
#: One lit Sector in a press line: its class, its lit Sub-sectors, its timeframes.
LIT_SECTOR_FORMAT = "{asset_class} on {timeframes}"
LIT_GROUPS_FORMAT = "{asset_class} ({groups}) on {timeframes}"
LIT_NAMES_FORMAT = "{asset_class} ({groups})"
LIT_SECTOR_JOIN = "; "
LIT_GROUP_JOIN = ", "
NO_SECTOR_LIT_LIST_TEXT = "no Sector lit"
#: The name of one Sub-sector's walk inside a Sector that Scan All walks by group.
GROUP_WALK_FORMAT = "{asset_class}: {group}"
#: The Sub-sector key for the rows filed under no group, walked last.
UNFILED_GROUP = ""
UNFILED_GROUP_TEXT = "no group"
UNLISTED_TEXT = "No configured venue lists {symbols}."
UNSERVED_TEXT = "No venue serves {labels}."
#: The zone line for the sizes the one venue a scan read serves no candle of.
UNSERVED_VENUE_TEXT = "{venue} serves no {labels} candle, so none is read."
#: The scan's own sentence for the markets it read that no built bot variant
#: trades. They stay in ``SectorScan.assets``, so they chart and they report.
UNTRADEABLE_TEXT = "Read and not traded, no bot variant trades {symbols}: {reason}"
#: What ends one UNTRADEABLE_TEXT sentence before the next, since the format
#: itself carries no stop; the last sentence keeps none.
UNTRADEABLE_SEPARATOR = ". "
SYMBOL_SEPARATOR = ", "
CALL_LINE_FORMAT = "{symbol} on {label}: {direction} reversal"
CALL_META_FORMAT = (
    "{direction} reversal · net {net:+.4f} · confidence {confidence}% "
    "· band position {band:.4f}"
)
CHART_LINE_FORMAT = "{bars} candles, last close {close:g}"
BAND_LINE_FORMAT = "lower {lower:g} · middle {middle:g} · upper {upper:g}"

PHASE_RUN_FORMAT = (
    "{phase}: {sectors} sector(s), {calls} call(s), {pulls} chart(s), "
    "{refused} refused by the gates"
)
PHASE_MARKET_FORMAT = (
    "{phase}: {markets} market(s), {calls} call(s), {pulls} chart(s), "
    "{refused} refused by the gates"
)
PHASE_BOTH_FORMAT = (
    "{phase}: {sectors} sector(s), {markets} market(s), {calls} call(s), "
    "{pulls} chart(s), {refused} refused by the gates"
)

AGREEMENT_ROW_FORMAT = "{label} {direction}"
AGREEMENT_ROW_SEPARATOR = " · "
AGREEMENT_LABEL_SEPARATOR = ", "
AGREEMENT_AGREED_TEXT = "Every timeframe agrees."
AGREEMENT_SINGLE_TEXT = "Only one timeframe voted."
AGREEMENT_CONTRADICTED_FORMAT = "Contradicted on {labels}."
AGREEMENT_LINE_FORMAT = "Timeframes: {rows}. {verdict}"

TIMEFRAME_COUNT_FORMAT = (
    "{scanned} of {available} timeframe(s) at {seconds:.4f}s per round"
)
TIMEFRAME_DEFERRED_FORMAT = "{scanned} of {available} scanned, deferred {labels}"

#: The direction a vote contradicts, which is the one the call did not name.
OPPOSITE_DIRECTION = {
    SignalDirection.BULLISH: SignalDirection.BEARISH,
    SignalDirection.BEARISH: SignalDirection.BULLISH,
}

CANDLE_READ_FAILED_LOG = "ATA-SPM candle read failed on %s %s: %s"
HISTORY_READ_FAILED_LOG = "ATA-SPM earlier candle read failed on %s %s: %s"
MARKET_READ_FAILED_LOG = "ATA-SPM market read failed on %s: %s"
CLASS_READ_FAILED_LOG = "ATA-SPM market list read failed on %s: %s"
CANDLE_SHAPE_LOG = "ATA-SPM candle row is not OHLCV: %s"
ASSET_READ_FAILED_LOG = "ATA-SPM asset read failed on %s: %s"
VOTE_FAILED_LOG = "ATA-SPM vote failed on %s %s: %s"
PROGRESS_FAILED_LOG = "ATA-SPM progress callable failed on %s: %s"

#: The lines one Scan Now press writes, in the order its phases run.
SCAN_PRESSED_TEXT = (
    "ATA-SPM scan pressed: {sectors}, ticker '{ticker}', target {hits} hit(s)"
)
SCAN_BUSY_TEXT = "ATA-SPM scan pressed while a scan is running; press ignored"
SCAN_ALL_PRESSED_TEXT = (
    "ATA-SPM scan all pressed: {sectors}, every timeframe, no hit target"
)
NO_TIMEFRAME_LIST_TEXT = "no timeframe"
TIMEFRAME_LIST_JOIN = " "
MARKET_READ_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: {candles} candle(s)"
MARKET_EMPTY_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: no candles"
MARKET_REFUSED_TEXT = "ATA-SPM read {symbol} on {label} from {venue}: refused, {reason}"
HIT_TEXT = "ATA-SPM hit: {call}"
SCAN_FINISHED_TEXT = "ATA-SPM scan finished: {headline} · {meta}. {method}"
SCAN_NOTE_TEXT = "ATA-SPM scan finished: {note}"
SCAN_EMPTY_TEXT = "ATA-SPM scan finished: no sector to scan"
SCAN_FAILED_TEXT = "ATA-SPM scan failed: {error}"
#: The Trading Gate Activity line a rate refusal mid-scan leaves on its venue.
SCAN_HOLD_FORMAT = (
    "ATA-SPM: {venue} refused a read for its rate limit; the scan waits "
    "{seconds:.0f} s, then reads it once more: {refusal}"
)


def asset_class_named(name: Any) -> str:
    """The live ``ASSET_CLASSES`` name one given class name resolves to.

    A name ``ASSET_CLASSES`` holds answers itself, a name ``RETIRED_CLASSES``
    maps answers that class whatever its case and spaces, and every other name
    answers ``NO_ASSET_CLASS``.
    """
    asked = str(name or "")
    if asked in ASSET_CLASSES:
        return asked
    folded = asked.strip().lower()
    if folded in ASSET_CLASSES:
        return folded
    return RETIRED_CLASSES.get(folded, NO_ASSET_CLASS)


def timeframes_for(asset_class: Any) -> tuple:
    """The four timeframes one asset class is scanned on.

    Crypto reads ``CRYPTO_TIMEFRAMES`` and every other class reads
    ``SLOWER_TIMEFRAMES``.
    """
    if str(asset_class) == CLASS_CRYPTO:
        return CRYPTO_TIMEFRAMES
    return SLOWER_TIMEFRAMES


def timeframe_label(timeframe: Any) -> str:
    """The check-box wording ``TIMEFRAME_LABELS`` gives one timeframe key."""
    return TIMEFRAME_LABELS.get(str(timeframe), str(timeframe))


def scan_budget_s(asset_class: Any) -> int:
    """The seconds one asset's rounds have to finish inside.

    ``SHORTEST_TIMEFRAME_SECONDS`` reads the first timeframe of the class.
    """
    return SHORTEST_TIMEFRAME_SECONDS[timeframes_for(asset_class)[0]]


def timeframes_supported(round_seconds: Any, asset_class: Any) -> int:
    """How many timeframes one asset is scanned on, from a measured round.

    Never under ``MIN_TIMEFRAMES_PER_ASSET`` and never over the count
    ``timeframes_for`` lists; ``NO_ROUND_MEASURED`` answers that count.
    """
    available = len(timeframes_for(asset_class))
    cost = float(round_seconds or NO_ROUND_MEASURED)
    if cost <= NO_ROUND_MEASURED:
        return available
    fits = int(scan_budget_s(asset_class) // cost)
    return max(MIN_TIMEFRAMES_PER_ASSET, min(available, fits))


def direction_name(direction: Any) -> str:
    """One ``SignalDirection`` as the word the screen prints."""
    return DIRECTION_NAMES.get(direction, DIRECTION_NEUTRAL)


def confidence_pct(confidence: Any) -> int:
    """One confidence ratio as the whole percent the panel prints."""
    return round(float(confidence) * PERCENT_PER_RATIO_UNIT)


def hits_target(asked: Any) -> int:
    """The hits one empty-field scan stops at.

    Text that is not a whole number, and any count under 1, read as
    ``DEFAULT_HITS_PER_SCAN``.
    """
    try:
        held = int(str(asked).strip())
    except (TypeError, ValueError):
        return DEFAULT_HITS_PER_SCAN
    if held < 1:
        return DEFAULT_HITS_PER_SCAN
    return held


def walks_order(scan: Any) -> bool:
    """Whether one ``Sector`` or ``SectorScan`` walks its list market by market.

    A ``walk_all`` scan walks the whole list; a ``hit_target`` above
    ``NO_HIT_TARGET`` walks it until that many hits.
    """
    if getattr(scan, "walk_all", False):
        return True
    return int(getattr(scan, "hit_target", NO_HIT_TARGET)) > NO_HIT_TARGET


def is_rate_limited(refusal: Any) -> bool:
    """Whether one refusal names a 429, by ``RATE_LIMIT_MARKS``."""
    text = str(refusal or "")
    return any(mark in text for mark in RATE_LIMIT_MARKS)


def retry_after_s(refusal: Any) -> float:
    """The ``Retry-After`` seconds one refusal carries, or ``NO_HOLD_S``."""
    found = RETRY_AFTER_PATTERN.search(str(refusal or ""))
    return float(found.group(1)) if found else NO_HOLD_S


class ReadPace:
    """One clock per host: the least gap between two reads, and the hold a 429 leaves.

    ``wait`` sleeps until the host's next read may start; ``take``, called
    when a read ends, books the next one ``pace_s`` after that end, or the
    hold a refusal naming a 429 leaves, its ``Retry-After`` or the host's
    ``hold_s``.
    """

    def __init__(
        self,
        pace_s: Any,
        hold_s: Any,
        clock: Callable = time.monotonic,
        sleep: Callable = time.sleep,
        on_hold: Optional[Callable] = None,
    ) -> None:
        self._pace_s = {str(k): float(v) for k, v in dict(pace_s).items()}
        self._hold_s = {str(k): float(v) for k, v in dict(hold_s).items()}
        self._clock = clock
        self._sleep = sleep
        self._on_hold = on_hold
        self._next_at: dict = {}
        self._lock = threading.Lock()
        self.holds: list = []

    def pace_of(self, host: Any) -> float:
        """The gap this pace keeps on one host, ``NO_HOLD_S`` for an unknown one."""
        return self._pace_s.get(str(host), NO_HOLD_S)

    def wait(self, host: Any) -> float:
        """Sleep until ``host`` may be read, and answer the seconds slept."""
        key = str(host)
        with self._lock:
            gap = self._next_at.get(key, NO_HOLD_S) - self._clock()
        if gap > NO_HOLD_S:
            self._sleep(gap)
        return max(gap, NO_HOLD_S)

    def take(self, host: Any, refusal: Any = "") -> float:
        """Book ``host``'s next read from this read's end: ``pace_of`` later, or
        a 429's hold, told to ``_on_hold``; answer the hold, ``NO_HOLD_S`` for none."""
        key = str(host)
        hold = NO_HOLD_S
        if is_rate_limited(refusal):
            hold = retry_after_s(refusal) or self._hold_s.get(key, NO_HOLD_S)
            self.holds.append((key, hold))
            if self._on_hold is not None:
                self._on_hold(key, hold, str(refusal))
        with self._lock:
            self._next_at[key] = self._clock() + max(hold, self.pace_of(key))
        return hold


def paced_read(pace: Any, host: Any, read: Callable) -> tuple:
    """One read through ``pace``: wait, read, and read once more after the hold a 429 leaves.

    ``read`` answers ``(venue, candles, refusal)``. A second refusal stands;
    no third read is made. With no ``pace`` the read runs once, unpaced.
    """
    if pace is None:
        return read()
    pace.wait(host)
    try:
        answered = read()
    except BaseException:
        pace.take(host)
        raise
    if pace.take(host, answered[2]) <= NO_HOLD_S:
        return answered
    pace.wait(host)
    try:
        answered = read()
    except BaseException:
        pace.take(host)
        raise
    pace.take(host, answered[2])
    return answered


@dataclass
class MarketOrder:
    """One class's rows in the order a by-volume scan walks them.

    ``source`` names what ordered ``listings``; ``figures`` holds each
    symbol's volume figure and ``unfigured`` counts the rows that had none.
    """

    listings: list = field(default_factory=list)
    source: str = UNSTATED_ORDER_SOURCE_TEXT
    figures: dict = field(default_factory=dict)
    unfigured: int = 0
    #: The names the venue lists but does not trade, kept off ``listings``.
    dead: list = field(default_factory=list)
    #: The contract symbols whose underlying no class holds, kept off ``listings``
    #: and named on the order line.
    unplaced: list = field(default_factory=list)
    #: What the class declares about being reached from home and about a wired
    #: venue, drawn at the end of ``source_line`` so no count sits after it.
    deploy: str = ""

    @property
    def by_volume(self) -> bool:
        """True while at least one row was ranked by a figure."""
        return bool(self.figures)

    @property
    def symbols(self) -> list:
        """Each row's symbol, first walked first."""
        return [symbol_of(one) for one in self.listings]

    @property
    def source_line(self) -> str:
        """``source``, with ``ORDER_UNFIGURED_FORMAT`` while rows had no figure.

        ``deploy`` ends the line through ``ORDER_DEPLOY_FORMAT``, so the class
        declaration is read last and no count follows it.
        """
        held = self.source
        if self.by_volume and self.unfigured:
            held = ORDER_UNFIGURED_FORMAT.format(source=held, unfigured=self.unfigured)
        if self.deploy:
            held = ORDER_DEPLOY_FORMAT.format(source=held, deploy=self.deploy)
        return held


@dataclass
class TickerPlacement:
    """One typed ticker placed: the row read and the class that lists it.

    ``typed`` is the text as the operator wrote it; ``symbol`` is the name
    the class lists it under, which the scan and the zone carry.
    """

    listing: Any
    asset_class: str
    typed: str = ""

    @property
    def symbol(self) -> str:
        """The symbol ``listing`` names."""
        return symbol_of(self.listing)

    @property
    def venue(self) -> str:
        """The venue ``listing`` names, empty for a row no venue lists."""
        return str(getattr(self.listing, "venue", "") or "")


def order_line(order: MarketOrder, read: Any) -> str:
    """``ORDER_LINE_FORMAT`` over the first ``read`` symbols of ``order``.

    The symbols after ``read`` are counted into ``ORDER_UNREAD_FORMAT``, and
    ``order.dead`` and ``order.unplaced`` are each named once through their
    own format.
    """
    symbols = order.symbols
    held = max(0, int(read or 0))
    named = SYMBOL_SEPARATOR.join(symbols[:held]) or NO_MARKET_TEXT
    if len(symbols) > held:
        named = ORDER_UNREAD_FORMAT.format(markets=named, unread=len(symbols) - held)
    line = ORDER_LINE_FORMAT.format(source=order.source_line, markets=named)
    if order.dead:
        line = ORDER_DEAD_FORMAT.format(
            line=line,
            count=len(order.dead),
            names=SYMBOL_SEPARATOR.join(str(one) for one in order.dead),
        )
    if order.unplaced:
        line = ORDER_UNPLACED_FORMAT.format(
            line=line,
            count=len(order.unplaced),
            names=SYMBOL_SEPARATOR.join(str(one) for one in order.unplaced),
        )
    return line


#: The key a pushed candidate carries the venue its markets were read from under.
CANDIDATE_VENUE_KEY = "venue"


def candidate_venue(candidate: Any) -> str:
    """The venue id a pushed ``candidate`` names under ``CANDIDATE_VENUE_KEY``,
    empty for a candidate naming none."""
    held = candidate.get(CANDIDATE_VENUE_KEY) if isinstance(candidate, dict) else None
    return str(held or "").strip()


@dataclass(frozen=True)
class ScanProgress:
    """Where one by-volume walk stands: ``read`` of ``total`` markets and
    ``hits`` so far, the figures ``SCAN_PROGRESS_FORMAT`` prints."""

    asset_class: str
    read: int
    total: int
    hits: int
    #: ``SCAN_MARKET_LINE_FORMAT`` over the market just read, empty before one.
    line: str = ""
    #: The market just read, empty before one.
    symbol: str = ""
    #: ``panel_rows_for`` over the market just read: its Indicator Voting
    #: Panel rows, one per timeframe, which the zone draws while it walks.
    panel: dict = field(default_factory=dict)
    #: This sector's place in an all-sectors walk, ``NO_SECTORS_WALKED`` outside one.
    at: int = NO_SECTORS_WALKED
    sectors: int = NO_SECTORS_WALKED
    #: The ``Sector.name`` walked, empty where it is the class itself.
    sector: str = ""

    @property
    def walked(self) -> str:
        """The name the counter draws: ``sector`` where given, else ``asset_class``."""
        return self.sector or self.asset_class

    @property
    def text(self) -> str:
        """``SCAN_PROGRESS_FORMAT`` over this record, or ``SCAN_LISTING_FORMAT``
        while ``total`` is still ``NO_MARKETS_READ``; the ``SCAN_ALL_`` pair
        while ``sectors`` counts a walk."""
        walking = self.sectors > NO_SECTORS_WALKED
        if self.total <= NO_MARKETS_READ:
            if walking:
                return SCAN_ALL_LISTING_FORMAT.format(
                    asset_class=self.walked, at=self.at, sectors=self.sectors
                )
            return SCAN_LISTING_FORMAT.format(asset_class=self.walked)
        if walking:
            return SCAN_ALL_PROGRESS_FORMAT.format(
                asset_class=self.walked,
                at=self.at,
                sectors=self.sectors,
                read=self.read,
                total=self.total,
                hits=self.hits,
            )
        return SCAN_PROGRESS_FORMAT.format(
            asset_class=self.walked,
            read=self.read,
            total=self.total,
            hits=self.hits,
        )


class WalkProgress:
    """The ``progress`` an all-sectors walk reports through: each sector's
    ``ScanProgress`` carrying its place among ``names`` and the hits of
    every sector so far, so one count rises over the whole walk.
    """

    def __init__(self, progress: Optional[Callable], names: Any) -> None:
        self._progress = progress
        self._names = [str(one) for one in names]
        self._hits: dict = {}

    def place_of(self, name: Any) -> int:
        """The sector's place in the walk, counted from one."""
        asked = str(name)
        return self._names.index(asked) + 1 if asked in self._names else 1

    def listing(self, asset_class: Any, name: Any = "") -> None:
        """Say the market list of the sector ``name``, of ``asset_class``, is being read."""
        self.take(
            ScanProgress(
                asset_class=str(asset_class),
                read=NO_MARKETS_READ,
                total=NO_MARKETS_READ,
                hits=0,
                sector=str(name or asset_class),
            )
        )

    def take(self, progress: ScanProgress) -> None:
        """Hand the host one ``ScanProgress`` with the walk's place and its hits."""
        if self._progress is None:
            return
        self._hits[progress.walked] = int(progress.hits)
        self._progress(
            ScanProgress(
                asset_class=progress.asset_class,
                read=progress.read,
                total=progress.total,
                hits=sum(self._hits.values()),
                line=progress.line,
                symbol=progress.symbol,
                panel=progress.panel,
                at=self.place_of(progress.walked),
                sectors=len(self._names),
                sector=progress.walked,
            )
        )


@dataclass
class Sector:
    """One scan the ATA-SPM zone holds, and the timeframes ticked on it.

    ``ticker`` names one market inside the sector and ``listings`` holds that
    market's own row, so ``_listings_for`` reads one market and asks no asset
    source; a ``hit_target`` above ``NO_HIT_TARGET`` reads ``listings`` in
    ``order`` market by market and stops at that many hits; ``walk_all``
    reads every row of ``listings`` and stops at no count.
    """

    name: str
    asset_class: str = CLASS_CRYPTO
    timeframes: tuple = ()
    ticker: str = ""
    listings: tuple = ()
    hit_target: int = NO_HIT_TARGET
    order: Optional[MarketOrder] = None
    walk_all: bool = False

    def ticked(self) -> tuple:
        """The ticked timeframes, in the order this sector's class lists them."""
        held = {str(one) for one in self.timeframes}
        return tuple(one for one in timeframes_for(self.asset_class) if one in held)

    def boxes(self) -> list:
        """One row per check box: its key, its wording and whether it is ticked."""
        held = {str(one) for one in self.timeframes}
        return [
            [one, timeframe_label(one), one in held]
            for one in timeframes_for(self.asset_class)
        ]


@dataclass
class AssetVote:
    """One asset's vote on one timeframe, as the twelve voters cast it."""

    symbol: str
    timeframe: str
    direction: SignalDirection = SignalDirection.NEUTRAL
    net_score: float = 0.0
    confidence: float = 0.0
    band_position: float = MIDLINE_POSITION
    band_direction: SignalDirection = SignalDirection.NEUTRAL
    signals: list = field(default_factory=list)
    bullish_count: int = 0
    bearish_count: int = 0
    neutral_count: int = 0
    summary: Optional[VotingSummary] = None

    def panel_row(self) -> dict:
        """This vote as one Indicator Voting Panel row for its timeframe.

        The keys are the ones ``IndicatorVotingPanel.update_data`` reads
        off each timeframe.
        """
        return {
            "bullish": self.bullish_count,
            "bearish": self.bearish_count,
            "neutral": self.neutral_count,
            "net_score": self.net_score,
            "confidence": self.confidence,
            "direction": direction_name(self.direction).upper(),
            "signals": [
                {
                    "indicator": one.indicator,
                    "direction": one.direction.name,
                    "confidence": round(one.confidence, 3),
                    "details": dict(getattr(one, "details", None) or {}),
                }
                for one in self.signals
            ],
            "locks": [],
        }

    @property
    def is_reversal(self) -> bool:
        """True while the band voter and the consensus name one direction.

        A ``SignalDirection.NEUTRAL`` on either side is not a reversal.
        """
        if self.direction == SignalDirection.NEUTRAL:
            return False
        return self.band_direction == self.direction

    @property
    def direction_text(self) -> str:
        """The vote's direction as the word the screen prints."""
        return direction_name(self.direction)


@dataclass
class TimeframeScan:
    """What one ticked timeframe of one sector returned.

    ``short`` names every asset whose history reached fewer than
    ``MIN_CANDLES_TO_VOTE`` candles, which is reported and never voted;
    ``read`` holds the candle count each asset's read answered, and
    ``last_close`` the last close those candles carried.
    """

    timeframe: str
    votes: list = field(default_factory=list)
    unread: list = field(default_factory=list)
    short: list = field(default_factory=list)
    read: dict = field(default_factory=dict)
    #: Each asset's last close, the price untradeable_markets reads; a read that
    #: answered no candle leaves the asset out.
    last_close: dict = field(default_factory=dict)

    @property
    def calls(self) -> list:
        """The votes on this timeframe carrying a reversal."""
        return [one for one in self.votes if one.is_reversal]


@dataclass
class RoundCost:
    """What one scan round costs: one asset, one timeframe, read to vote."""

    rounds: int = 0
    seconds: float = 0.0

    def take(self, seconds: Any) -> None:
        """Take one more round of ``seconds`` into the running total."""
        self.rounds += 1
        self.seconds += float(seconds)

    @property
    def per_round_s(self) -> float:
        """The seconds one round cost, ``NO_ROUND_MEASURED`` before any ran."""
        if self.rounds <= 0:
            return NO_ROUND_MEASURED
        return self.seconds / self.rounds


@dataclass
class TimeframeAgreement:
    """Phase eight: every timeframe one asset voted on, and their verdict."""

    symbol: str
    direction: SignalDirection = SignalDirection.NEUTRAL
    rows: tuple = ()
    against: tuple = ()

    @property
    def agreed(self) -> bool:
        """True while more than one timeframe voted and none named the opposite."""
        return len(self.rows) > 1 and not self.against

    @property
    def verdict(self) -> str:
        """Whether the timeframes agree, one contradicts, or only one voted."""
        if self.against:
            return AGREEMENT_CONTRADICTED_FORMAT.format(
                labels=AGREEMENT_LABEL_SEPARATOR.join(self.against)
            )
        if len(self.rows) > 1:
            return AGREEMENT_AGREED_TEXT
        return AGREEMENT_SINGLE_TEXT

    @property
    def text(self) -> str:
        """The one line a post and the ATA-SPM zone both read this from."""
        return AGREEMENT_LINE_FORMAT.format(
            rows=AGREEMENT_ROW_SEPARATOR.join(
                AGREEMENT_ROW_FORMAT.format(label=label, direction=word)
                for label, word in self.rows
            ),
            verdict=self.verdict,
        )


@dataclass
class SectorScan:
    """What one scan returned across every timeframe ticked on it.

    A ``ticker`` says the scan read one market on ``venue``, which is what
    ``MARKET_LINE_FORMAT`` and ``MARKET_META_FORMAT`` are written for; a
    ``hit_target`` says it read ``markets_read`` markets in ``order``, which
    is what ``VOLUME_META_FORMAT`` and ``stopped_at_target`` are written for,
    and ``walk_all`` says it read every one of them. ``judged`` says
    ``_scan_until_hits`` walked the scan, so ``hits`` holds the votes
    ``ata_gate_scan.GateScan.would_fire`` admitted out of the ``pulls`` it
    judged.
    """

    sector: str
    asset_class: str = CLASS_CRYPTO
    ticker: str = ""
    venue: str = ""
    assets: list = field(default_factory=list)
    timeframes: list = field(default_factory=list)
    note: str = ""
    round_seconds: float = NO_ROUND_MEASURED
    deferred: tuple = ()
    unlisted: tuple = ()
    unserved: tuple = ()
    #: The symbols this scan read that no built bot variant trades, kept in
    #: ``assets`` so each one still charts and still reports.
    untradeable: tuple = ()
    hit_target: int = NO_HIT_TARGET
    markets_read: int = NO_MARKETS_READ
    stopped_at_target: bool = False
    order: MarketOrder = field(default_factory=MarketOrder)
    judged: bool = False
    hits: list = field(default_factory=list)
    pulls: list = field(default_factory=list)
    #: The first refusal a venue gave one of ``assets``, empty while none did.
    refusal: str = ""
    walk_all: bool = False

    @property
    def by_volume(self) -> bool:
        """True while ``hit_target`` or ``walk_all`` set the scan to walk ``order``."""
        return walks_order(self)

    @property
    def supported(self) -> int:
        """How many timeframes the measured round supports for this class."""
        return timeframes_supported(self.round_seconds, self.asset_class)

    @property
    def votes(self) -> list:
        """Every vote this sector's timeframes cast, in scan order."""
        found: list = []
        for one in self.timeframes:
            found.extend(one.votes)
        return found

    @property
    def calls(self) -> list:
        """A judged scan's ``hits``, or every vote carrying a reversal."""
        if self.judged:
            return list(self.hits)
        return [one for one in self.votes if one.is_reversal]

    def hit_on(self, timeframe: Any) -> Optional[AssetVote]:
        """The hit ``timeframe`` carries, or None while none fired there."""
        asked = str(timeframe)
        return next((one for one in self.hits if one.timeframe == asked), None)


@dataclass
class IndicatorMessage:
    """One confirming voter and the standardised sentence explaining it."""

    indicator: str
    label: str
    message: str


@dataclass
class ChartPull:
    """The chart one reversal call was made on, and its confirming messages.

    ``image`` is that chart rendered to a PNG, which the post's caption
    captions, ``venue_posts`` holds what each push target's folder took,
    ``candles`` are the ``chart_candles`` rows those images drew and
    ``overlays`` the keys ``overlays_for_voters`` gave them. A call ``gates``
    refused carries the default empty ``ChartImage``. ``window`` is the
    call's own candle count, the newest of ``candles`` the images draw.
    """

    symbol: str
    timeframe: str
    direction: SignalDirection = SignalDirection.NEUTRAL
    bars: int = NO_BARS
    first_ts: float = NO_TIMESTAMP
    last_ts: float = NO_TIMESTAMP
    last_close: float = NO_BAND_VALUE
    band_upper: float = NO_BAND_VALUE
    band_middle: float = NO_BAND_VALUE
    band_lower: float = NO_BAND_VALUE
    closes: tuple = ()
    agreement: Optional[TimeframeAgreement] = None
    messages: list = field(default_factory=list)
    landing_strip_side: str = ""
    landing_strip_candles: int = NO_BARS
    otd_pct: float = NO_BAND_VALUE
    gates: ata_gate_scan.GateScan = field(default_factory=ata_gate_scan.GateScan)
    panel: dict = field(default_factory=dict)
    image: ChartImage = field(default_factory=ChartImage)
    venue_posts: dict = field(default_factory=dict)
    candles: list = field(default_factory=list)
    overlays: tuple = ()
    window: Optional[int] = None


@dataclass(frozen=True)
class ChartCall:
    """One call as the Charts tab draws it: the picture its venue images carry.

    ``overlays`` are the keys the images switched on, ``readings`` the
    ``(voter, message)`` pairs ``set_call`` takes, ``caption`` the root
    image's ``post_caption``, ``candles`` the ``chart_candles`` rows and
    ``window`` the newest of them the images draw.
    """

    symbol: str
    timeframe: str
    direction: str
    voters: tuple = ()
    overlays: tuple = ()
    readings: tuple = ()
    caption: str = ""
    candles: tuple = ()
    window: Optional[int] = None


def chart_call(vote: "AssetVote", pull: ChartPull) -> ChartCall:
    """The ``ChartCall`` of one ``vote`` and the ``ChartPull`` phase three drew for it."""
    return ChartCall(
        symbol=vote.symbol,
        timeframe=vote.timeframe,
        direction=vote.direction_text,
        voters=tuple(one.indicator for one in confirming_signals(vote)),
        overlays=tuple(pull.overlays),
        readings=tuple((one.indicator, one.message) for one in pull.messages or ()),
        caption=post_caption(vote),
        candles=tuple(pull.candles),
        window=pull.window,
    )


@dataclass
class AtaSpmRun:
    """One ATA-SPM run: what phases one, two and three each produced.

    ``calls`` holds the votes the live chains would fire and ``pulls`` their
    charts; ``refused`` holds the ``ata_gate_scan.GateScan`` of every other
    vote, which drew no chart and reached no bucket.
    """

    scans: list = field(default_factory=list)
    calls: list = field(default_factory=list)
    pulls: list = field(default_factory=list)
    refused: list = field(default_factory=list)

    @property
    def phase(self) -> str:
        """The last phase this run reached, and what it produced.

        A scan carrying a ``SectorScan.ticker`` counts as a market and every
        other scan as a sector, so the line says which kind this run read.
        """
        if not self.scans:
            return PHASE_UNRUN
        reached = PHASE_EVALUATE
        if self.calls:
            reached = PHASE_IDENTIFY
        if self.pulls:
            reached = PHASE_PULL
        markets = sum(1 for one in self.scans if one.ticker)
        counts = {
            "phase": reached,
            "sectors": len(self.scans) - markets,
            "markets": markets,
            "calls": len(self.calls),
            "pulls": len(self.pulls),
            "refused": len(self.refused),
        }
        if not markets:
            return PHASE_RUN_FORMAT.format(**counts)
        if not counts["sectors"]:
            return PHASE_MARKET_FORMAT.format(**counts)
        return PHASE_BOTH_FORMAT.format(**counts)

    def report(self) -> dict:
        """The run as the ATA-SPM zone's status line reads it.

        The Ready to Send count belongs to the bucket, and the host holding
        one writes it in beside ``phase``.
        """
        return {"phase": self.phase}


def band_signal(summary: Any) -> Optional[Signal]:
    """The ``BAND_INDICATOR`` vote inside one ``VotingSummary``."""
    for one in getattr(summary, "signals", []) or []:
        if getattr(one, "indicator", "") == BAND_INDICATOR and not one.abstained:
            return one
    return None


def band_position_of(signal: Any) -> float:
    """The ``BAND_POSITION_KEY`` reading one band signal published."""
    if signal is None:
        return MIDLINE_POSITION
    details = getattr(signal, "details", None) or {}
    found = details.get(BAND_POSITION_KEY)
    if found is None:
        return MIDLINE_POSITION
    return float(found)


def build_vote(symbol: Any, timeframe: Any, summary: VotingSummary) -> AssetVote:
    """One ``AssetVote`` from the ``VotingSummary`` the engine answered."""
    band = band_signal(summary)
    return AssetVote(
        symbol=str(symbol),
        timeframe=str(timeframe),
        direction=summary.consensus_direction,
        net_score=float(summary.net_score),
        confidence=float(summary.consensus_confidence),
        band_position=band_position_of(band),
        band_direction=(
            band.direction if band is not None else SignalDirection.NEUTRAL
        ),
        signals=list(summary.signals),
        bullish_count=int(summary.bullish_count),
        bearish_count=int(summary.bearish_count),
        neutral_count=int(summary.neutral_count),
        summary=summary,
    )


def candles_for(candle_source: Any, symbol: str, timeframe: str) -> list:
    """The candles one source holds for one symbol on one timeframe.

    A source that raises answers no candles, so the timeframe reads unread.
    """
    if candle_source is None:
        return []
    try:
        return list(candle_source(symbol, timeframe) or [])
    except Exception as exc:  # noqa: BLE001 - the source is host-supplied
        logger.debug(CANDLE_READ_FAILED_LOG, symbol, timeframe, exc)
        return []


def earlier_candles(
    history_source: Any, symbol: str, timeframe: str, candles: list
) -> list:
    """The candles ``history_source`` answers opening before ``candles``' first, oldest first; a refused read answers none."""
    if history_source is None or not candles:
        return []
    first_s = float(getattr(candles[0], "timestamp", NO_TIMESTAMP))
    try:
        held = list(history_source(symbol, timeframe, first_s) or [])
    except Exception as exc:
        logger.debug(HISTORY_READ_FAILED_LOG, symbol, timeframe, exc)
        return []
    return [one for one in held if float(getattr(one, "timestamp", first_s)) < first_s]


class MarketMemo:
    """One market's candles by timeframe, held from ``_vote_one`` to ``pull``
    so ``_scan_until_hits`` asks ``candle_source`` for each timeframe once."""

    def __init__(self, candle_source: Any) -> None:
        self._source = candle_source
        self._symbol = ""
        self._held: dict = {}

    def __call__(self, symbol: Any, timeframe: Any) -> list:
        key = str(symbol)
        if key != self._symbol:
            self._symbol = key
            self._held = {}
        frame = str(timeframe)
        if frame not in self._held:
            self._held[frame] = candles_for(self._source, symbol, timeframe)
        return list(self._held[frame])


def _listings_for(asset_source: Any, sector: Sector) -> list:
    """The asset rows one source holds for one sector.

    A ``Sector.listings`` naming one market, and a sector ``walks_order``
    answers True for, are answered from ``listings`` outright; a source that
    raises answers none, so the sector reads its unwired note.
    """
    if sector.listings or walks_order(sector):
        return list(sector.listings)
    if asset_source is None:
        return []
    try:
        return list(asset_source(sector.name, sector.asset_class) or [])
    except Exception as exc:  # noqa: BLE001 - the source is host-supplied
        logger.debug(ASSET_READ_FAILED_LOG, sector.name, exc)
        return []


def sector_key_of(rows: Any, typed: Any) -> str:
    """The sector name the asset rows carry, ``typed`` while they carry none.

    ``ata_asset_maps.MAPS`` stamps each row with the sector it is listed
    under, so a sector typed as an earlier taxonomy named it is scanned and
    labelled under the sector now holding its markets.
    """
    for one in rows or []:
        named = str(getattr(one, "sector", "") or "")
        if named:
            return named
    return str(typed)


def symbol_of(listing: Any) -> str:
    """The symbol one asset row names, whether it is a row or a bare name."""
    return str(getattr(listing, "symbol", listing))


def market_of(
    market_source: Any, ticker: Any, asset_class: Any
) -> Optional[TickerPlacement]:
    """The ``TickerPlacement`` a typed ticker names, the chosen class first.

    A source answering a bare row is read as a row of ``asset_class``; a
    source that is None, and a source that raises, both answer None, which
    ``SectorBoard.compute`` reads as a ticker no class lists.
    """
    if market_source is None:
        return None
    try:
        placed = market_source(ticker, asset_class)
    except Exception as exc:  # noqa: BLE001 - the source is host-supplied
        logger.debug(MARKET_READ_FAILED_LOG, ticker, exc)
        return None
    if placed is None or isinstance(placed, TickerPlacement):
        return placed
    return TickerPlacement(
        listing=placed, asset_class=str(asset_class), typed=str(ticker or "")
    )


def markets_of(class_source: Any, asset_class: Any) -> MarketOrder:
    """Every asset row one class holds, as the ``MarketOrder`` the source ranked.

    A source answering a bare list carries ``UNSTATED_ORDER_SOURCE_TEXT``; a
    source that is None, and a source that raises, both answer no rows, so
    the scan reads ``NO_ASSET_TEXT``.
    """
    if class_source is None:
        return MarketOrder()
    try:
        answered = class_source(asset_class)
    except Exception as exc:  # noqa: BLE001 - the source is host-supplied
        logger.debug(CLASS_READ_FAILED_LOG, asset_class, exc)
        return MarketOrder()
    if isinstance(answered, MarketOrder):
        return answered
    return MarketOrder(listings=list(answered or []))


def kept_order(
    group_source: Any, order: MarketOrder, asset_class: Any, groups: Any
) -> MarketOrder:
    """``order`` kept by ``group_source`` to ``groups`` of ``asset_class``; no groups or no source keeps it whole."""
    held = tuple(groups or ())
    if group_source is None or not held:
        return order
    try:
        answered = group_source(order, asset_class, held)
    except Exception as exc:  # noqa: BLE001 - the source is host-supplied
        logger.debug(CLASS_READ_FAILED_LOG, asset_class, exc)
        return MarketOrder()
    return answered if isinstance(answered, MarketOrder) else MarketOrder()


def is_listed(listing: Any) -> bool:
    """True while a row names a venue; a bare name states none and reads listed."""
    return bool(getattr(listing, "listed", True))


def candle_close(candle: Any) -> Optional[float]:
    """One candle's close as a finite number, None for a row carrying none."""
    held = getattr(candle, "close", None)
    return float(held) if sizing.rule_published(held) else None


def scanned_closes(timeframes: Any) -> dict:
    """Each market's last close across a scan's timeframes, the first timeframe
    that read one answering for it."""
    found: dict = {}
    for one in timeframes or ():
        for symbol, close in dict(getattr(one, "last_close", None) or {}).items():
            found.setdefault(str(symbol), float(close))
    return found


def price_of(listing: Any, prices: Any = None) -> Optional[float]:
    """One row's own price out of ``prices``, None while no read answered one."""
    held = (prices or {}).get(symbol_of(listing))
    return float(held) if held is not None else None


def rate_of(listing: Any, prices: Any = None) -> sizing.QuoteRate:
    """``sizing.quote_rate`` of one row at the price ``prices`` holds for its ``sizing.rate_symbol``."""
    symbol = symbol_of(listing)
    quote = sizing.rate_quote(symbol)
    held = (prices or {}).get(sizing.rate_symbol(quote)) if quote else None
    return sizing.quote_rate(symbol, held)


def untradeable_markets(listings: Any, prices: Any = None) -> tuple:
    """The symbol of every row whose own published rules select a bot variant
    ``sizing.VARIANTS_BUILT`` does not hold, read at the price its own candles
    closed at, out of ``prices``, with no venue asked.

    A row ``prices`` does not name is read at no price, the case
    ``sizing.tradeable_answer`` answers ``TRADEABLE_UNKNOWN`` for.
    """
    return tuple(
        symbol_of(one)
        for one in listings or ()
        if sizing.untradeable_reason(
            getattr(one, "rules", None),
            price_of(one, prices),
            rate=rate_of(one, prices),
        )
    )


def untradeable_note(note: Any, listings: Any, prices: Any = None) -> str:
    """``note`` with one ``UNTRADEABLE_TEXT`` sentence after it per distinct
    reason, each naming the rows carrying that reason.

    ``note`` comes back unchanged while no row carries a reason.
    """
    grouped: dict = {}
    for one in listings or ():
        reason = sizing.untradeable_reason(
            getattr(one, "rules", None),
            price_of(one, prices),
            rate=rate_of(one, prices),
        )
        if reason:
            grouped.setdefault(reason, []).append(symbol_of(one))
    held = str(note or "")
    for at, (reason, symbols) in enumerate(grouped.items()):
        sentence = UNTRADEABLE_TEXT.format(
            symbols=SYMBOL_SEPARATOR.join(symbols), reason=reason
        )
        joiner = UNTRADEABLE_SEPARATOR if at else " "
        held = f"{held}{joiner}{sentence}" if held else sentence
    return held


def serves(listing: Any, timeframe: Any) -> bool:
    """True while a row's venue answers ``timeframe``, or the row states none."""
    asked = getattr(listing, "serves", None)
    if asked is None:
        return True
    return bool(asked(timeframe))


def evaluate(
    sectors: Any,
    asset_source: Optional[Callable] = None,
    candle_source: Optional[Callable] = None,
    engine: Optional[VotingEngine] = None,
    clock: Optional[Callable] = None,
    message_format: Optional[str] = None,
    max_supporting_indicators: Any = NO_INDICATOR_CAP,
    progress: Optional[Callable] = None,
    history_source: Optional[Callable] = None,
) -> list:
    """Phase one: scan every ``Sector`` on the timeframes ticked on it.

    Phase eight caps each sector at ``timeframes_supported`` of the ticked
    timeframes, measured from the ``RoundCost`` the rounds so far took. A
    sector ``walks_order`` answers True for and a ``Sector.ticker`` market
    are walked by ``_scan_until_hits``, which judges each vote through
    ``pull`` and ``history_source`` as it goes and hands ``progress`` its
    ``ScanProgress``; a market and a ``walk_all`` sector have no target, so
    every vote is judged.
    """
    voter = engine if engine is not None else VotingEngine()
    ticker = clock if clock is not None else time.perf_counter
    cost = RoundCost()
    scans: list = []
    for sector in list(sectors or []):
        rows = _listings_for(asset_source, sector)
        listed = [one for one in rows if is_listed(one)]
        assets = [symbol_of(one) for one in listed]
        ticked = sector.ticked()
        served = [one for one in ticked if any(serves(row, one) for row in listed)]
        scan = SectorScan(
            sector=sector.name,
            asset_class=sector.asset_class,
            ticker=sector.ticker,
            venue=SYMBOL_SEPARATOR.join(
                dict.fromkeys(
                    str(getattr(one, "venue", "") or "")
                    for one in rows
                    if getattr(one, "venue", "")
                )
            ),
            assets=assets,
            unlisted=tuple(symbol_of(one) for one in rows if not is_listed(one)),
            unserved=(
                tuple(one for one in ticked if one not in served) if listed else ()
            ),
        )
        if not rows:
            scan.note = NO_ASSET_TEXT.format(asset_class=sector.asset_class)
        elif not listed:
            scan.note = UNLISTED_TEXT.format(
                symbols=SYMBOL_SEPARATOR.join(scan.unlisted)
            )
        elif not ticked:
            scan.note = NO_TIMEFRAME_TEXT
        if walks_order(sector) or sector.ticker:
            scan.hit_target = int(sector.hit_target)
            scan.walk_all = bool(sector.walk_all)
            scan.order = (
                sector.order
                if sector.order is not None
                else MarketOrder(listings=list(rows))
            )
            memo = MarketMemo(candle_source)
            _scan_until_hits(
                voter,
                assets,
                served,
                memo,
                cost,
                ticker,
                scan,
                _gate_judge(
                    memo, message_format, max_supporting_indicators, history_source
                ),
                progress,
            )
            scan.assets = assets[: scan.markets_read]
            _name_untradeable(scan, listed)
            scan.round_seconds = cost.per_round_s
            scans.append(scan)
            continue
        for at, timeframe in enumerate(served):
            if len(scan.timeframes) >= timeframes_supported(
                cost.per_round_s, sector.asset_class
            ):
                scan.deferred = tuple(served[at:])
                break
            scan.timeframes.append(
                _scan_timeframe(voter, assets, timeframe, candle_source, cost, ticker)
            )
        _name_untradeable(scan, listed)
        scan.round_seconds = cost.per_round_s
        scans.append(scan)
    return scans


# Named after the note above, so a market no variant trades is reported
# beside whatever else the scan has to say about the sector.
def _name_untradeable(scan: SectorScan, listed: list) -> None:
    """``scan.untradeable`` and the note's ``UNTRADEABLE_TEXT`` sentences, each
    row read at the last close ``scanned_closes`` holds for it."""
    prices = scanned_closes(scan.timeframes)
    scan.untradeable = untradeable_markets(listed, prices)
    scan.note = untradeable_note(scan.note, listed, prices)


def _scan_timeframe(
    voter: VotingEngine,
    assets: list,
    timeframe: str,
    candle_source: Any,
    cost: RoundCost,
    clock: Callable,
) -> TimeframeScan:
    """One timeframe of one sector: a vote per asset the source can read.

    ``_vote_one`` reads each asset, so a history under ``MIN_CANDLES_TO_VOTE``
    joins ``short`` and every asset read is one round ``cost`` takes.
    """
    found = TimeframeScan(timeframe=timeframe)
    for symbol in assets:
        _vote_one(voter, symbol, timeframe, candle_source, cost, clock, found)
    return found


def _vote_one(
    voter: VotingEngine,
    symbol: str,
    timeframe: str,
    candle_source: Any,
    cost: RoundCost,
    clock: Callable,
    found: TimeframeScan,
) -> Optional[AssetVote]:
    """One asset on one timeframe: read, vote, and record the round and the
    read's last close on ``found``.

    Answers the ``AssetVote`` cast, or None when the asset joined ``unread``
    or ``short``.
    """
    started = clock()
    candles = candles_for(candle_source, symbol, timeframe)
    found.read[symbol] = len(candles)
    if not candles:
        found.unread.append(symbol)
        cost.take(clock() - started)
        return None
    close = candle_close(candles[-1])
    if close is not None:
        found.last_close[symbol] = close
    if len(candles) < MIN_CANDLES_TO_VOTE:
        found.short.append(symbol)
        cost.take(clock() - started)
        return None
    try:
        summary = voter.compute_all(candles, timeframe)
    except Exception as exc:  # noqa: BLE001 - one asset never stops a scan
        logger.debug(VOTE_FAILED_LOG, symbol, timeframe, exc)
        found.unread.append(symbol)
        cost.take(clock() - started)
        return None
    vote = build_vote(symbol, timeframe, summary)
    found.votes.append(vote)
    cost.take(clock() - started)
    return vote


def _gate_judge(
    candle_source: Any,
    message_format: Optional[str],
    max_supporting_indicators: Any,
    history_source: Optional[Callable] = None,
) -> Callable:
    """The callable ``_scan_until_hits`` judges one vote with: ``pull`` over
    the vote's own scan, so the gates read that market's other timeframes."""

    def judge(vote: AssetVote, scan: SectorScan) -> ChartPull:
        return pull(
            vote,
            candle_source,
            message_format,
            agreement_for([scan], vote),
            panel_rows_for([scan], vote.symbol),
            max_supporting_indicators,
            history_source,
        )

    return judge


def _tell_progress(
    progress: Optional[Callable],
    scan: SectorScan,
    total: int,
    line: str = "",
    symbol: str = "",
) -> None:
    """Hand ``progress`` one ``ScanProgress`` over ``scan`` carrying ``line``
    and ``symbol``'s voting rows; a callable that raises never stops the walk.

    The rows are what the ATA-SPM zone draws while the walk runs, so the
    panel shows the reading of the market under read rather than its line.
    """
    if progress is None:
        return
    try:
        progress(
            ScanProgress(
                asset_class=scan.asset_class,
                read=scan.markets_read,
                total=total,
                hits=len(scan.hits),
                line=line,
                symbol=str(symbol),
                panel=panel_rows_for([scan], symbol) if symbol else {},
                sector=str(scan.sector),
            )
        )
    except Exception as exc:  # noqa: BLE001 - the callable is host-supplied
        logger.debug(PROGRESS_FAILED_LOG, scan.asset_class, exc)


def market_line(symbol: str, frames: list, votes: list, pulls: list) -> str:
    """``SCAN_MARKET_LINE_FORMAT`` for one market the walk read: the timeframes
    that answered candles, the vote count, and the verdict from ``pulls``.

    A hit names its timeframes through ``SCAN_MARKET_HIT_FORMAT``, a refused
    vote names ``GateScan.blocked`` through ``SCAN_MARKET_BLOCKED_FORMAT``.
    """
    read = [
        timeframe_label(one.timeframe)
        for one in frames
        if symbol not in one.unread and symbol not in one.short
    ]
    fired = [timeframe_label(one.timeframe) for one in pulls if one.gates.would_fire]
    if fired:
        verdict = SCAN_MARKET_HIT_FORMAT.format(labels=SCAN_LINE_JOIN.join(fired))
    elif pulls:
        names: list = []
        for one in pulls:
            side = VOTE_SIDES.get(one.direction)
            readings = one.gates.side_readings(side) if side else one.gates.readings
            names.extend(
                reading.name
                for reading in readings
                if reading.state == ata_gate_scan.STATE_BLOCKED
                and reading.name not in names
            )
        verdict = SCAN_MARKET_BLOCKED_FORMAT.format(
            names=SYMBOL_SEPARATOR.join(names) or NO_MARKET_TEXT
        )
    elif read:
        verdict = SCAN_MARKET_NO_VOTE_TEXT
    else:
        verdict = SCAN_MARKET_UNREAD_TEXT
    return SCAN_MARKET_LINE_FORMAT.format(
        symbol=symbol,
        timeframes=SCAN_LINE_JOIN.join(read) or NO_MARKET_TEXT,
        votes=len(votes),
        verdict=verdict,
    )


def _scan_until_hits(
    voter: VotingEngine,
    assets: list,
    timeframes: list,
    candle_source: Any,
    cost: RoundCost,
    clock: Callable,
    scan: SectorScan,
    judge: Callable,
    progress: Optional[Callable] = None,
) -> None:
    """Market by market, every timeframe each, until ``scan.hit_target`` hits,
    with ``progress`` handed one ``ScanProgress`` after each market and each hit.

    Each market's votes are judged by ``judge`` in timeframe order after its
    last timeframe is read, a ``GateScan.would_fire`` verdict is one hit into
    ``scan.hits``, every ``ChartPull`` joins ``scan.pulls``, the hit that
    reaches the target ends the walk with ``scan.stopped_at_target`` True, and
    a target of ``NO_HIT_TARGET`` walks every market and stops at no count.
    """
    frames = [TimeframeScan(timeframe=one) for one in timeframes]
    scan.timeframes = frames
    scan.markets_read = NO_MARKETS_READ
    scan.stopped_at_target = False
    scan.judged = True
    if not frames:
        return
    total = len(assets)
    most = scan.hit_target if scan.hit_target > NO_HIT_TARGET else total * len(frames)
    _tell_progress(progress, scan, total)
    for symbol in assets:
        scan.markets_read += 1
        votes = [
            vote
            for vote in (
                _vote_one(
                    voter, symbol, found.timeframe, candle_source, cost, clock, found
                )
                for found in frames
            )
            if vote is not None
        ]
        judged: list = []
        for vote in votes:
            held = judge(vote, scan)
            scan.pulls.append(held)
            judged.append(held)
            if not held.gates.would_fire:
                continue
            scan.hits.append(vote)
            _pin_emit(
                HIT_PIN,
                actual=len(scan.hits),
                expected=most,
                ok=len(scan.hits) <= most,
                context={
                    "asset_class": scan.asset_class,
                    "symbol": vote.symbol,
                    "timeframe": vote.timeframe,
                    "direction": vote.direction_text,
                    "firing_side": held.gates.firing_side,
                    "net_score": vote.net_score,
                    "confidence": vote.confidence,
                    "markets_read": scan.markets_read,
                },
            )
            if NO_HIT_TARGET < scan.hit_target <= len(scan.hits):
                scan.stopped_at_target = True
                _tell_progress(
                    progress,
                    scan,
                    total,
                    market_line(symbol, frames, votes, judged),
                    symbol,
                )
                return
        _tell_progress(
            progress, scan, total, market_line(symbol, frames, votes, judged), symbol
        )


def agreement_for(scans: Any, vote: AssetVote) -> TimeframeAgreement:
    """Phase eight: every timeframe one call's asset voted on, and their verdict.

    A vote naming ``OPPOSITE_DIRECTION`` of the call contradicts it, and a
    ``SignalDirection.NEUTRAL`` vote is neither.
    """
    rows: list = []
    against: list = []
    opposite = OPPOSITE_DIRECTION.get(vote.direction)
    for scan in list(scans or []):
        for one in scan.timeframes:
            for held in one.votes:
                if held.symbol != vote.symbol:
                    continue
                label = timeframe_label(held.timeframe)
                rows.append((label, held.direction_text))
                if opposite is not None and held.direction == opposite:
                    against.append(label)
    return TimeframeAgreement(
        symbol=vote.symbol,
        direction=vote.direction,
        rows=tuple(rows),
        against=tuple(against),
    )


def midline_after(candles: Any, at: Any) -> list:
    """The Bollinger middle band at every candle after index ``at``.

    ``BollingerBands`` computes its published band on each window, so the
    target phase seven measures against moves with the market.
    """
    band = BollingerBands()
    held = list(candles or [])
    found: list = []
    for index in range(int(at) + 1, len(held)):
        signal = band.compute(held[: index + 1])
        details = getattr(signal, "details", None) or {}
        found.append(float(details.get(BAND_MIDDLE_KEY, NO_BAND_VALUE)))
    return found


def identify(scans: Any) -> list:
    """Phase two: every vote one run cast, strongest consensus first.

    ``run`` judges each one on its ``ata_gate_scan.GateScan``, and
    ``SectorScan.calls`` keeps the ``AssetVote.is_reversal`` rows for the
    sector readback.
    """
    votes: list = []
    for scan in list(scans or []):
        votes.extend(scan.votes)
    votes.sort(key=lambda one: -abs(one.net_score))
    return votes


def confirming_signals(vote: AssetVote) -> list:
    """The voters that read the chart and voted the call's own direction."""
    return [
        one
        for one in vote.signals
        if not one.abstained and one.direction == vote.direction
    ]


def reading_values(details: Any, keys: Any) -> Optional[dict]:
    """Every reading in ``keys`` one voter published, or None while one is missing.

    A key ``READING_WORDS`` names prints as one of its two words, so a
    boolean reading reads as the fact it carries.
    """
    found: dict = {}
    for key in keys:
        held = details.get(key)
        if held is None:
            return None
        words = READING_WORDS.get(key)
        found[key] = held if words is None else words[0 if held else 1]
    return found


def indicator_message(
    signal: Any, message_format: Optional[str] = None
) -> IndicatorMessage:
    """One confirming voter as its standardised sentence.

    ``message_format`` is the wording the ATA-SPM settings page sets, and
    ``MESSAGE_FORMAT`` is what an unset page leaves. A typed format naming a
    key outside ``MESSAGE_FORMAT_KEYS``, or one ``str.format`` cannot parse,
    is refused under ``MESSAGE_FORMAT_REFUSED_LOG`` and the standard wording
    is written, so no setting stops a scan.
    """
    name = str(getattr(signal, "indicator", ""))
    label, keys, reading_format = READINGS.get(name, (name, (), ""))
    details = getattr(signal, "details", None) or {}
    values = reading_values(details, keys)
    reading = (
        reading_format.format(value=values[keys[0]], **values)
        if reading_format and values
        else NO_READING_TEXT
    )
    fields = {
        "label": label,
        "reading": reading,
        "direction": direction_name(signal.direction),
        "confidence": confidence_pct(signal.confidence),
    }
    written = message_format or MESSAGE_FORMAT
    try:
        message = written.format(**fields)
    except (KeyError, IndexError, ValueError) as exc:
        logger.warning(
            MESSAGE_FORMAT_REFUSED_LOG, repr(exc), ", ".join(MESSAGE_FORMAT_KEYS)
        )
        message = MESSAGE_FORMAT.format(**fields)
    return IndicatorMessage(indicator=name, label=label, message=message)


def panel_rows_for(scans: Any, symbol: Any) -> dict:
    """Every timeframe one asset voted on, as Indicator Voting Panel rows.

    The panel ATA-SMP carries reads only these rows, which come off the
    markets ATA-SMP scanned.
    """
    found: dict = {}
    for scan in list(scans or []):
        for one in scan.votes:
            if one.symbol == str(symbol):
                found[one.timeframe] = one.panel_row()
    return ata_gate_scan.composite_rows(found)


def proximity_of(candles: Any, settings: Any) -> Any:
    """The ``detect_bb_proximity`` reading, which carries the landing strip.

    ``ata_gate_scan.band_reading`` takes it at ``settings``, the reading a
    ``PhantomBot`` takes on its own timeframe.
    """
    return ata_gate_scan.band_reading(candles, settings)


def chart_candles(candles: Any) -> list:
    """The pulled candles as ``native_chart.Candle`` rows, value for value.

    Only the timestamp field is renamed, and a source missing any OHLCV field
    answers no rows.
    """
    try:
        return [
            Candle(
                time=int(one.timestamp),
                open=float(one.open),
                high=float(one.high),
                low=float(one.low),
                close=float(one.close),
                volume=float(one.volume),
            )
            for one in candles or []
        ]
    except (AttributeError, TypeError, ValueError) as exc:
        logger.debug(CANDLE_SHAPE_LOG, exc)
        return []


def post_caption(vote: AssetVote) -> str:
    """The standardised message one call's root chart image carries.

    ``ata_spm_push.compose`` writes ``FIXED_HEADER``, the headline and the
    address; the root image serves every push target, so no row's own header
    reaches it. It is imported here because that module reads this one.
    """
    from . import ata_spm_push

    headline = ata_spm_push.POST_HEADLINE_FORMAT.format(
        symbol=vote.symbol,
        label=timeframe_label(vote.timeframe),
        vote=ata_spm_push.vote_word(vote.direction_text),
    )
    return ata_spm_push.compose((headline,))


def render_pull_image(
    vote: AssetVote,
    candles: Any,
    max_supporting_indicators: Any = NO_INDICATOR_CAP,
    messages: Any = (),
    window: Optional[int] = None,
) -> ChartImage:
    """The call's own chart drawn to a PNG under ``ata_post_paths``.

    The overlays are the voters ``confirming_signals`` answered capped by
    ``max_supporting_indicators``, ``direction`` and ``messages`` are the
    markup, ``window`` is the newest candles drawn, and ``prune_post_images``
    bounds the store once the PNG is written.
    """
    held = chart_candles(candles)
    stamp = int(held[-1].time) if held else NO_TIMESTAMP
    path = ata_post_paths.post_image_path(vote.symbol, vote.timeframe, stamp)
    image = render_chart_png(
        held,
        vote.symbol,
        timeframe_label(vote.timeframe),
        path,
        voters=[one.indicator for one in confirming_signals(vote)],
        max_overlays=int(max_supporting_indicators or NO_INDICATOR_CAP),
        direction=vote.direction_text,
        readings=[(one.indicator, one.message) for one in messages or ()],
        caption=post_caption(vote),
        window=window,
    )
    ata_post_paths.prune_post_images(path)
    return image


def pull(
    vote: AssetVote,
    candle_source: Optional[Callable] = None,
    message_format: Optional[str] = None,
    agreement: Optional[TimeframeAgreement] = None,
    rows: Optional[dict] = None,
    max_supporting_indicators: Any = NO_INDICATOR_CAP,
    history_source: Optional[Callable] = None,
) -> ChartPull:
    """Phase three: the chart the call was made on, with its messages.

    ``ata_gate_scan.scan_gates`` reads the live trade gates over the chart
    first, and only while that scan answers ``would_fire`` does
    ``render_pull_image`` draw the PNG the post carries and
    ``ata_venue_folders.write_venue_posts`` fill each push target's folder
    from the same candles. A refused market leaves ``image`` and
    ``venue_posts`` empty and writes no file. With a ``history_source`` the
    images also read the ``earlier_candles`` before the call's, which feed
    only the formulas, and draw every candle of the call as their ``window``.
    """
    candles = candles_for(candle_source, vote.symbol, vote.timeframe)
    band = band_signal(vote)
    details = getattr(band, "details", None) or {}
    settings = ata_gate_scan.scan_settings(vote.symbol)
    proximity = proximity_of(candles, settings)
    gates = ata_gate_scan.scan_gates(
        vote.symbol,
        vote.timeframe,
        candles,
        vote.summary,
        proximity,
        rows,
        settings,
    )
    messages = [
        indicator_message(one, message_format) for one in confirming_signals(vote)
    ]
    held = ChartPull(
        symbol=vote.symbol,
        timeframe=vote.timeframe,
        direction=vote.direction,
        bars=len(candles),
        first_ts=(
            float(getattr(candles[0], "timestamp", NO_TIMESTAMP))
            if candles
            else NO_TIMESTAMP
        ),
        last_ts=(
            float(getattr(candles[-1], "timestamp", NO_TIMESTAMP))
            if candles
            else NO_TIMESTAMP
        ),
        last_close=(
            float(getattr(candles[-1], "close", NO_BAND_VALUE))
            if candles
            else NO_BAND_VALUE
        ),
        band_upper=float(details.get(BAND_UPPER_KEY, NO_BAND_VALUE)),
        band_middle=float(details.get(BAND_MIDDLE_KEY, NO_BAND_VALUE)),
        band_lower=float(details.get(BAND_LOWER_KEY, NO_BAND_VALUE)),
        closes=tuple(float(getattr(one, "close", NO_BAND_VALUE)) for one in candles),
        agreement=agreement,
        messages=messages,
        landing_strip_side=str(getattr(proximity, "landing_strip_side", "") or ""),
        landing_strip_candles=int(
            getattr(proximity, "landing_strip_candles", NO_BARS) or NO_BARS
        ),
        otd_pct=minimum_opposing_trade_distance_pct_from_config(settings),
        gates=gates,
        panel=dict(rows or {}),
    )
    if gates.would_fire:
        from .ata_venue_folders import write_venue_posts

        charted = (
            earlier_candles(history_source, vote.symbol, vote.timeframe, candles)
            + candles
        )
        held.window = len(candles) if history_source is not None else None
        held.candles = chart_candles(charted)
        held.overlays, _undrawn = overlays_for_voters(
            [one.indicator for one in confirming_signals(vote)],
            int(max_supporting_indicators or NO_INDICATOR_CAP),
        )
        held.image = render_pull_image(
            vote, charted, max_supporting_indicators, messages, held.window
        )
        held.venue_posts = write_venue_posts(
            vote, held, charted, max_supporting_indicators
        )
    return held


def run(
    sectors: Any,
    asset_source: Optional[Callable] = None,
    candle_source: Optional[Callable] = None,
    engine: Optional[VotingEngine] = None,
    message_format: Optional[str] = None,
    clock: Optional[Callable] = None,
    max_supporting_indicators: Any = NO_INDICATOR_CAP,
    progress: Optional[Callable] = None,
    history_source: Optional[Callable] = None,
) -> AtaSpmRun:
    """Phases one, two, three and eight in order, as one ``AtaSpmRun``.

    ``ata_gate_scan.GateScan.would_fire`` is the one judgement: a vote it
    answers True for reaches ``calls`` and ``pulls``, and from there the
    bucket, and every other vote leaves its scan in ``refused``. A
    ``SectorScan.judged`` scan, by volume or one market, judged its own
    votes inside ``evaluate`` and hands over ``hits`` and ``pulls``; every
    other scan's votes are judged here. ``progress`` reaches ``evaluate``,
    and ``history_source`` reaches every ``pull``.
    """
    scans = evaluate(
        sectors,
        asset_source,
        candle_source,
        engine,
        clock,
        message_format,
        max_supporting_indicators,
        progress,
        history_source,
    )
    found = AtaSpmRun(scans=scans)
    for scan in scans:
        if not scan.judged:
            continue
        found.calls.extend(scan.hits)
        for held in scan.pulls:
            if held.gates.would_fire:
                found.pulls.append(held)
            else:
                found.refused.append(held.gates)
    for vote in identify([one for one in scans if not one.judged]):
        held = pull(
            vote,
            candle_source,
            message_format,
            agreement_for(scans, vote),
            panel_rows_for(scans, vote.symbol),
            max_supporting_indicators,
            history_source,
        )
        if held.gates.would_fire:
            found.calls.append(vote)
            found.pulls.append(held)
        else:
            found.refused.append(held.gates)
    return found


#: The index ``SectorBoard.scan_now`` answers when it added no sector.
NO_NEW_SECTOR = -1


class SectorBoard:
    """The sectors the ATA-SPM zone holds, and the run its last scan left.

    Every host owning an ATA-SPM zone keeps one of these, so the sector
    field, the Sector toggles, the four check boxes and Scan Now behave alike.
    ``selected`` maps each lit Sector to its lit Sub-sectors, none meaning the
    whole Sector; ``layer`` names the Sector whose Sub-sectors show.
    """

    def __init__(self) -> None:
        self.sectors: list = []
        self.text = ""
        self.asset_class = CLASS_CRYPTO
        self.timeframes: tuple = timeframes_for(CLASS_CRYPTO)
        self.class_ticks: dict = {}
        self.selected: dict = {}
        self.layer = ""
        self.layer_page = 0
        self.run: Optional[AtaSpmRun] = None
        self.note = ""
        #: Where the running scan stands, None while none runs.
        self.progress: Optional[ScanProgress] = None
        #: One ``ChartCall`` per called symbol across every run ``take`` took.
        self.chart_calls: dict = {}

    def chart_call(self, symbol: Any) -> Optional[ChartCall]:
        """The ``ChartCall`` held for ``symbol``, None for a market no run called."""
        return self.chart_calls.get(str(symbol))

    @property
    def scanning(self) -> bool:
        """True while ``progress`` holds a running scan's record."""
        return self.progress is not None

    @property
    def progress_text(self) -> str:
        """``SCAN_PROGRESS_FORMAT`` over ``progress``, empty while none runs."""
        return self.progress.text if self.progress is not None else ""

    @property
    def progress_panel(self) -> Optional[tuple]:
        """The market under read and its voting rows, None while none runs.

        The ATA-SPM zone draws this as its Indicator Voting Panel while the
        walk runs, in place of one text line per market.
        """
        held = self.progress
        if held is None or not held.symbol or not held.panel:
            return None
        return (held.symbol, dict(held.panel))

    def sector_at(self, at: Any) -> Optional[Sector]:
        """The sector one zone index shows, or None while the board is empty."""
        if not self.sectors:
            return None
        held = max(0, min(int(at or 0), len(self.sectors) - 1))
        return self.sectors[held]

    def set_text(self, text: Any) -> None:
        """Take what the operator typed into the ticker field, clearing ``note``."""
        self.text = str(text or "").strip()
        self.note = ""

    def show_class(self, name: Any) -> bool:
        """Make ``name`` the class whose four timeframes the row offers, each class keeping its own ticks."""
        asked = asset_class_named(name)
        if not asked:
            return False
        if asked != self.asset_class:
            self.class_ticks[self.asset_class] = tuple(self.timeframes)
            self.asset_class = asked
            self.timeframes = tuple(self.class_ticks.get(asked, timeframes_for(asked)))
        return True

    def lit_classes(self) -> tuple:
        """The lit Sectors, in ``ASSET_CLASSES`` order."""
        return tuple(one for one in ASSET_CLASSES if one in self.selected)

    def groups_of(self, name: Any) -> tuple:
        """The lit Sub-sectors of one Sector, empty where it walks whole or is dark."""
        return tuple(self.selected.get(asset_class_named(name), ()))

    def toggle_sector(self, name: Any, groups: Any = ()) -> bool:
        """Light a dark Sector, opening its layer where it has ``groups``, or darken a lit one; answer whether lit."""
        self.note = ""
        asked = asset_class_named(name)
        if not asked:
            return False
        if asked in self.selected:
            del self.selected[asked]
            if self.layer == asked:
                self.close_layer()
            return False
        self.selected[asked] = ()
        self.show_class(asked)
        if tuple(groups or ()):
            self.layer = asked
            self.layer_page = 0
        return True

    def toggle_group(self, group: Any, groups: Any = ()) -> bool:
        """Light or darken one of ``groups``, the ``layer`` Sector's Sub-sectors, and answer whether it is lit."""
        self.note = ""
        held = tuple(str(one) for one in groups or ()) if self.layer else ()
        asked = str(group or "")
        if asked not in held:
            return False
        lit = set(self.selected.get(self.layer, ()))
        lit.symmetric_difference_update({asked})
        self.selected[self.layer] = tuple(one for one in held if one in lit)
        return asked in lit

    def turn_page(self, page: Any) -> int:
        """Show page ``page`` of the ``layer`` Sector's Sub-sectors, and answer it."""
        self.layer_page = max(int(page), 0) if type(page) is int else 0
        return self.layer_page

    def close_layer(self) -> None:
        """Show the Sector buttons again; every Sector and Sub-sector stays as lit."""
        self.layer = ""
        self.layer_page = 0

    def lit_text(self, at: Any = 0) -> str:
        """Each lit Sector as ``LIT_SECTOR_FORMAT`` or ``LIT_GROUPS_FORMAT`` words it, for a press line."""
        parts = []
        for asset_class in self.lit_classes():
            ticks = TIMEFRAME_LIST_JOIN.join(
                timeframe_label(one) for one in self._ticks_for(asset_class, at)
            )
            groups = LIT_GROUP_JOIN.join(self.groups_of(asset_class))
            parts.append(
                (LIT_GROUPS_FORMAT if groups else LIT_SECTOR_FORMAT).format(
                    asset_class=asset_class,
                    groups=groups,
                    timeframes=ticks or NO_TIMEFRAME_LIST_TEXT,
                )
            )
        return LIT_SECTOR_JOIN.join(parts) or NO_SECTOR_LIT_LIST_TEXT

    def lit_names(self) -> str:
        """Each lit Sector, with its lit Sub-sectors in ``LIT_NAMES_FORMAT``, for the Scan All press line."""
        parts = []
        for asset_class in self.lit_classes():
            groups = LIT_GROUP_JOIN.join(self.groups_of(asset_class))
            parts.append(
                LIT_NAMES_FORMAT.format(asset_class=asset_class, groups=groups)
                if groups
                else asset_class
            )
        return LIT_SECTOR_JOIN.join(parts) or NO_SECTOR_LIT_LIST_TEXT

    def _ticks_for(self, asset_class: str, at: Any) -> tuple:
        """The ticks one Sector scans on: the entry on screen's, else its class's own."""
        sector = self.sector_at(at)
        if sector is not None and sector.asset_class == asset_class:
            return tuple(sector.timeframes)
        if asset_class == self.asset_class:
            return tuple(self.timeframes)
        return tuple(self.class_ticks.get(asset_class, timeframes_for(asset_class)))

    def toggle_timeframe(self, at: Any, key: Any) -> bool:
        """Tick or untick one timeframe, and answer its state.

        The sector shown carries the tick, and while the board holds none
        ``timeframes`` carries it until ``compute`` gives it to the sector
        the next scan adds.
        """
        sector = self.sector_at(at)
        asked = str(key)
        asset_class = self.asset_class if sector is None else sector.asset_class
        held = set(self.timeframes if sector is None else sector.timeframes)
        if asked in held:
            held.discard(asked)
        else:
            held.add(asked)
        ticked = tuple(one for one in timeframes_for(asset_class) if one in held)
        if sector is None:
            self.timeframes = ticked
        else:
            sector.timeframes = ticked
        return asked in held

    def boxes(self, at: Any) -> list:
        """The four check rows of the sector shown, or of the next scan's sector."""
        sector = self.sector_at(at)
        if sector is not None:
            return sector.boxes()
        held = {str(one) for one in self.timeframes}
        return [
            [one, timeframe_label(one), one in held]
            for one in timeframes_for(self.asset_class)
        ]

    def ticked_at(self, at: Any) -> tuple:
        """The timeframes ticked on the sector one zone index shows.

        While the board holds none, ``timeframes`` carries them.
        """
        sector = self.sector_at(at)
        if sector is None:
            return tuple(self.timeframes)
        return tuple(sector.timeframes)

    def compute(
        self,
        asset_source: Optional[Callable] = None,
        candle_source: Optional[Callable] = None,
        message_format: Optional[str] = None,
        max_supporting_indicators: Any = NO_INDICATOR_CAP,
        market_source: Optional[Callable] = None,
        class_source: Optional[Callable] = None,
        hit_target: Any = DEFAULT_HITS_PER_SCAN,
        at: Any = 0,
        progress: Optional[Callable] = None,
        history_source: Optional[Callable] = None,
        group_source: Optional[Callable] = None,
    ) -> tuple:
        """The scans this press holds, the index to show, the ``run`` and a note.

        A ``self.text`` that ``market_of`` places scans that one market under
        the class the placement names, a ``self.text`` the ``asset_source``
        answers rows for scans that whole sector under the name
        ``sector_key_of`` reads off the rows, anything else answers
        ``TICKER_UNHELD_FORMAT`` and runs nothing, and an empty ``self.text``
        scans what ``class_source`` lists for each lit Sector, kept by
        ``group_source`` to its lit Sub-sectors, until ``hit_target`` hits; no
        lit Sector answers ``NO_SECTOR_LIT_TEXT``. Nothing on the board is
        written until ``take``. Each press with text writes
        ``TICKER_RESOLVED_PIN`` once, and ``progress`` and ``history_source``
        reach ``run``. The sectors a Scan All left, and a by-volume scan of a
        dark Sector, are not walked again.
        """
        sectors = [
            one
            for one in self.sectors
            if not one.walk_all
            and (one.hit_target <= NO_HIT_TARGET or one.asset_class in self.selected)
        ]
        added = NO_NEW_SECTOR
        named = self.text
        ticked = self.ticked_at(at)
        if named:
            placed = market_of(market_source, named, self.asset_class)
            held, rows = (
                ("", [])
                if placed is not None
                else self._typed_sector(asset_source, named)
            )
            if placed is not None:
                self._say_resolved(named, placed.asset_class, placed=placed)
                added = self._market_at(sectors, placed, ticked)
            elif rows:
                key = sector_key_of(rows, named)
                self._say_resolved(named, held, sector=key)
                added = self._sector_at(sectors, key, self._ticks_for(held, at), held)
            else:
                note = TICKER_UNHELD_FORMAT.format(ticker=named)
                self._say_resolved(named, "", refusal=note)
                return (sectors, added, None, note)
        elif class_source is not None:
            if not self.selected:
                return (sectors, added, None, NO_SECTOR_LIT_TEXT)
            target = hits_target(hit_target)
            for asset_class in self.lit_classes():
                order = kept_order(
                    group_source,
                    markets_of(class_source, asset_class),
                    asset_class,
                    self.groups_of(asset_class),
                )
                shown = self._volume_at(
                    sectors,
                    order,
                    target,
                    self._ticks_for(asset_class, at),
                    asset_class,
                )
                added = shown if added == NO_NEW_SECTOR else added
        found = (
            run(
                sectors,
                asset_source,
                candle_source,
                message_format=message_format,
                max_supporting_indicators=max_supporting_indicators,
                progress=progress,
                history_source=history_source,
            )
            if sectors
            else None
        )
        return (sectors, added, found, "")

    def _say_resolved(
        self,
        typed: str,
        landed: str,
        placed: Optional[TickerPlacement] = None,
        sector: str = "",
        refusal: str = "",
    ) -> None:
        """Write ``TICKER_RESOLVED_PIN``: ``landed`` is the class the text
        named, ``asset_class`` the one chosen, and ok says a market or a
        sector was named; a move reads ok with the two classes apart."""
        _pin_emit(
            TICKER_RESOLVED_PIN,
            actual=landed,
            expected=self.asset_class,
            ok=not refusal,
            context={
                "typed": typed,
                "symbol": placed.symbol if placed is not None else "",
                "asset_class": landed,
                "venue": placed.venue if placed is not None else "",
                "moved": bool(landed) and landed != self.asset_class,
                "sector": sector,
                "refusal": refusal,
            },
        )

    def _typed_sector(self, asset_source: Any, named: str) -> tuple:
        """The class and rows ``asset_source`` answers for ``named``, the lit Sectors asked first."""
        walk = list(self.lit_classes()) + [self.asset_class, *ASSET_CLASSES]
        for asset_class in dict.fromkeys(walk):
            rows = _listings_for(
                asset_source, Sector(name=named, asset_class=asset_class)
            )
            if rows:
                return asset_class, rows
        return "", []

    def _sector_at(
        self, sectors: list, named: str, ticked: tuple, asset_class: str
    ) -> int:
        """The index one new sector of ``asset_class`` took in ``sectors``, ``NO_NEW_SECTOR`` when held."""
        if any(one.name == named and not walks_order(one) for one in sectors):
            return NO_NEW_SECTOR
        sectors.append(
            Sector(
                name=named,
                asset_class=asset_class,
                timeframes=ticked,
            )
        )
        return len(sectors) - 1

    def _market_at(self, sectors: list, placed: TickerPlacement, ticked: tuple) -> int:
        """The index of one placed market's scan in ``sectors``, appending it
        when new; the scan carries the class ``placed`` names and the ticks of
        ``ticked`` that class lists."""
        ticker = placed.symbol
        for at, one in enumerate(sectors):
            if one.ticker == ticker and one.asset_class == placed.asset_class:
                one.listings = (placed.listing,)
                return at
        held = {str(one) for one in ticked}
        sectors.append(
            Sector(
                name=ticker,
                asset_class=placed.asset_class,
                timeframes=tuple(
                    one for one in timeframes_for(placed.asset_class) if one in held
                ),
                ticker=ticker,
                listings=(placed.listing,),
            )
        )
        return len(sectors) - 1

    def _volume_at(
        self,
        sectors: list,
        order: MarketOrder,
        target: int,
        ticked: tuple,
        asset_class: str,
    ) -> int:
        """The index of ``asset_class``'s by-volume scan in ``sectors``, named for its lit Sub-sectors.

        A held one takes ``order`` and ``target`` again, so a re-press reads
        the class's markets as they rank now; a new one is appended.
        """
        key = asset_class
        groups = LIT_GROUP_JOIN.join(self.groups_of(key))
        name = (
            GROUP_WALK_FORMAT.format(asset_class=key, group=groups) if groups else key
        )
        for at, one in enumerate(sectors):
            if one.hit_target > NO_HIT_TARGET and one.asset_class == key:
                one.name = name
                one.listings = tuple(order.listings)
                one.order = order
                one.hit_target = target
                return at
        sectors.append(
            Sector(
                name=name,
                asset_class=key,
                timeframes=ticked,
                listings=tuple(order.listings),
                hit_target=target,
                order=order,
            )
        )
        return len(sectors) - 1

    def take(self, sectors: Any, added: Any, found: Any, note: Any = "") -> int:
        """Write what ``compute`` answered onto the board, and answer ``added``.

        The timeframe row follows the entry ``added`` names, so a placed market
        moves it to the class that lists the market, and ``progress`` clears.
        """
        self.sectors = list(sectors)
        self.note = str(note or "")
        self.progress = None
        if found is not None:
            self.run = found
            pulls = {(one.symbol, one.timeframe): one for one in found.pulls}
            for vote in found.calls:
                pull = pulls.get((vote.symbol, vote.timeframe))
                if pull is not None and pull.candles:
                    self.chart_calls[vote.symbol] = chart_call(vote, pull)
        shown = int(added)
        if shown != NO_NEW_SECTOR and 0 <= shown < len(self.sectors):
            self.show_class(self.sectors[shown].asset_class)
            self.timeframes = tuple(self.sectors[shown].timeframes)
        return shown

    def walk_plan(self, group_names: Optional[Callable] = None) -> list:
        """One ``(name, asset_class, groups)`` walk per lit Sector, a ``GROUP_WALK_CLASSES`` Sector one per Sub-sector."""
        plan: list = []
        for asset_class in self.lit_classes():
            groups = self.groups_of(asset_class)
            if asset_class not in GROUP_WALK_CLASSES or group_names is None:
                plan.append((asset_class, asset_class, groups))
                continue
            walked = groups or (*group_names(asset_class), UNFILED_GROUP)
            plan.extend(
                (
                    GROUP_WALK_FORMAT.format(
                        asset_class=asset_class, group=one or UNFILED_GROUP_TEXT
                    ),
                    asset_class,
                    (one,),
                )
                for one in walked
            )
        return plan

    def compute_all(
        self,
        asset_source: Optional[Callable] = None,
        candle_source: Optional[Callable] = None,
        message_format: Optional[str] = None,
        max_supporting_indicators: Any = NO_INDICATOR_CAP,
        class_source: Optional[Callable] = None,
        progress: Optional[Callable] = None,
        history_source: Optional[Callable] = None,
        group_source: Optional[Callable] = None,
        group_names: Optional[Callable] = None,
    ) -> tuple:
        """The scans a Scan All press holds, the index to show, the ``run`` and a note.

        One ``walk_all`` sector per ``walk_plan`` entry over ``group_names``,
        on every timeframe ``timeframes_for`` lists for its class and every
        market ``class_source`` lists, kept by ``group_source`` to its
        Sub-sectors, replaces what the board held; ``run`` walks every one of
        them with no hit target and ``history_source``. Each class's list is
        read once, and a Sub-sector walk that keeps no market for the rows
        filed under no group is left out. No lit Sector answers
        ``NO_SECTOR_LIT_TEXT`` and runs nothing. Nothing on the board is
        written until ``take``.
        """
        if not self.selected:
            return (list(self.sectors), NO_NEW_SECTOR, None, NO_SECTOR_LIT_TEXT)
        plan = self.walk_plan(group_names)
        listing = WalkProgress(progress, self.lit_classes())
        orders: dict = {}
        for asset_class in self.lit_classes():
            listing.listing(asset_class)
            orders[asset_class] = markets_of(class_source, asset_class)
        sectors: list = []
        for name, asset_class, groups in plan:
            order = kept_order(group_source, orders[asset_class], asset_class, groups)
            if groups == (UNFILED_GROUP,) and not order.listings:
                continue
            sectors.append(
                Sector(
                    name=name,
                    asset_class=asset_class,
                    timeframes=timeframes_for(asset_class),
                    listings=tuple(order.listings),
                    order=order,
                    walk_all=True,
                )
            )
        walk = WalkProgress(progress, [one.name for one in sectors])
        found = run(
            sectors,
            asset_source,
            candle_source,
            message_format=message_format,
            max_supporting_indicators=max_supporting_indicators,
            progress=walk.take,
            history_source=history_source,
        )
        return (sectors, 0, found, "")

    def scan_now(
        self,
        asset_source: Optional[Callable] = None,
        candle_source: Optional[Callable] = None,
        message_format: Optional[str] = None,
        max_supporting_indicators: Any = NO_INDICATOR_CAP,
        market_source: Optional[Callable] = None,
        class_source: Optional[Callable] = None,
        hit_target: Any = DEFAULT_HITS_PER_SCAN,
        at: Any = 0,
        progress: Optional[Callable] = None,
        history_source: Optional[Callable] = None,
        group_source: Optional[Callable] = None,
    ) -> int:
        """``compute`` and ``take`` on one thread, answering the index to show.

        ``NO_NEW_SECTOR`` answers that the field named nothing to scan.
        """
        sectors, added, found, note = self.compute(
            asset_source,
            candle_source,
            message_format,
            max_supporting_indicators,
            market_source,
            class_source,
            hit_target,
            at,
            progress,
            history_source,
            group_source,
        )
        return self.take(sectors, added, found, note)

    def report(self) -> dict:
        """The run report the ATA-SPM zone's line reads, empty before a scan."""
        if self.run is None:
            return {}
        return dict(self.run.report())

    def entries(self, entry_builder: Callable) -> list:
        """One zone entry per sector the last run scanned."""
        if self.run is None:
            return []
        return [entry_builder(one, self.run.pulls) for one in self.run.scans]
