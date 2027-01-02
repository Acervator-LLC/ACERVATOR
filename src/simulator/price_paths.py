"""A Back Test's price paths: ``path_rows`` plays a market's tablet rows forward, then backward, with noise."""

from __future__ import annotations

import hashlib
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Optional, Sequence

if TYPE_CHECKING:
    import numpy

LEAST_PATHS = 1
DEFAULT_PATHS = 1
#: The most paths ``run_paths`` lists for one run.
MOST_PATHS = 100_000
DEFAULT_NOISE_LOW_PCT = 10.0
DEFAULT_NOISE_HIGH_PCT = 25.0
LEAST_NOISE_PCT = 0.0
#: Under 100, so each ``factors`` value stays above zero.
MOST_NOISE_PCT = 99.0
PERCENT = 100.0
EVEN_ODDS = 0.5
SEED_BYTES = 8
DIGEST_CHUNK_BYTES = 1 << 20

TIME_COLUMN = 0
OPEN_COLUMN = 1
HIGH_COLUMN = 2
LOW_COLUMN = 3
CLOSE_COLUMN = 4
PRICE_COLUMNS = slice(OPEN_COLUMN, CLOSE_COLUMN + 1)
#: Rounding steps between a tablet price and its noised log offset, each at most one ulp of the largest log.
ROUNDING_STEPS = 8

SETTING_REFUSED_FORMAT = (
    "a Back Test takes {least_paths} or more price paths and a noise range from "
    "{least:g} to {most:g} percent, its low end at or under its high end, not "
    "{count!r}, {low!r} and {high!r}"
)
NOISE_REFUSED_FORMAT = (
    "a price path takes a noise range from {least:g} to {most:g} percent, its low "
    "end at or under its high end, not {low!r} and {high!r}"
)
UNREAD_DIGEST = ""


@dataclass(frozen=True)
class PathSetting:
    """What the user sets for a Back Test: its ``count`` of price paths and its noise range in percent."""

    count: int = DEFAULT_PATHS
    low_pct: float = DEFAULT_NOISE_LOW_PCT
    high_pct: float = DEFAULT_NOISE_HIGH_PCT

    def __post_init__(self) -> None:
        """Refuse a ``count`` ``count_of`` refuses or a range ``noise_range`` refuses, with ``SETTING_REFUSED_FORMAT``."""
        if (
            count_of(self.count) is None
            or noise_range(self.low_pct, self.high_pct) is None
        ):
            raise setting_refused(self.count, self.low_pct, self.high_pct)


@dataclass(frozen=True)
class PricePath:
    """One path of a run: its ``number``, the run's ``seed``, the noise range and the ``turn_ms`` it plays backward from."""

    number: int
    seed: int
    low_pct: float
    high_pct: float
    turn_ms: int

    def __post_init__(self) -> None:
        """Refuse a range ``noise_range`` refuses, with ``NOISE_REFUSED_FORMAT``, so each ``factors`` value stays above zero."""
        if noise_range(self.low_pct, self.high_pct) is None:
            raise ValueError(
                NOISE_REFUSED_FORMAT.format(
                    least=LEAST_NOISE_PCT,
                    most=MOST_NOISE_PCT,
                    low=self.low_pct,
                    high=self.high_pct,
                )
            )


@dataclass(frozen=True)
class NoiseReading:
    """One market's candles read against the tablet's: ``candles`` played, ``noised`` with a move, its share range, ``outside`` it and ``broken`` bounds."""

    candles: int = 0
    noised: int = 0
    lowest_pct: float = 0.0
    highest_pct: float = 0.0
    outside: int = 0
    broken: int = 0


@dataclass(frozen=True)
class Spread:
    """One bot's units held at the end of each of ``paths`` paths: the ``lowest``, the ``middle`` and the ``highest``."""

    bot_id: str
    symbol: str
    paths: int
    lowest: float
    middle: float
    highest: float


def percent_of(value: object) -> Optional[float]:
    """``value``, an int or a float from ``LEAST_NOISE_PCT`` to ``MOST_NOISE_PCT``, as a float; None for any other."""
    held: Optional[float] = None
    if type(value) is float:
        held = value
    elif type(value) is int:
        held = float(value)
    if held is None or not LEAST_NOISE_PCT <= held <= MOST_NOISE_PCT:
        return None
    return held


def count_of(value: object) -> Optional[int]:
    """``value``, an int from ``LEAST_PATHS`` to ``MOST_PATHS``; None for any other."""
    if type(value) is int and LEAST_PATHS <= value <= MOST_PATHS:
        return value
    return None


def noise_range(low_pct: object, high_pct: object) -> Optional[tuple[float, float]]:
    """``low_pct`` and ``high_pct`` through ``percent_of``, the low end at or under the high; None for any other."""
    low, high = percent_of(low_pct), percent_of(high_pct)
    if low is None or high is None or low > high:
        return None
    return low, high


def setting_refused(count: object, low_pct: object, high_pct: object) -> ValueError:
    """The ``ValueError`` of ``SETTING_REFUSED_FORMAT`` for ``count``, ``low_pct`` and ``high_pct``."""
    return ValueError(
        SETTING_REFUSED_FORMAT.format(
            least_paths=LEAST_PATHS,
            least=LEAST_NOISE_PCT,
            most=MOST_NOISE_PCT,
            count=count,
            low=low_pct,
            high=high_pct,
        )
    )


def path_setting(count: object, low_pct: object, high_pct: object) -> PathSetting:
    """The ``PathSetting`` of ``count``, ``low_pct`` and ``high_pct``, or ``ValueError`` of ``SETTING_REFUSED_FORMAT``."""
    paths, held = count_of(count), noise_range(low_pct, high_pct)
    if paths is None or held is None:
        raise setting_refused(count, low_pct, high_pct)
    return PathSetting(paths, *held)


def run_seed(run_id: str) -> int:
    """The seed of the run ``run_id``: the first ``SEED_BYTES`` of its sha256, as a whole number."""
    return int.from_bytes(
        hashlib.sha256(str(run_id).encode("utf-8")).digest()[:SEED_BYTES], "big"
    )


def market_seed(path: PricePath, exchange_id: str, asset: str) -> int:
    """The seed of one market on ``path``: ``run_seed`` of the path's seed, its number, ``exchange_id`` and ``asset``."""
    return run_seed(f"{path.seed}:{path.number}:{exchange_id}:{str(asset).upper()}")


def run_paths(setting: PathSetting, seed: int, turn_ms: int) -> list[PricePath]:
    """One ``PricePath`` for each number from 1 to ``setting.count``, on ``seed`` and ``turn_ms``."""
    return [
        PricePath(number, seed, setting.low_pct, setting.high_pct, int(turn_ms))
        for number in range(LEAST_PATHS, setting.count + 1)
    ]


def path_end_ms(start_ms: int, turn_ms: int, step_ms: int) -> int:
    """The close of the last backward candle of a tablet whose first candle closes at ``start_ms``."""
    return 2 * int(turn_ms) - int(start_ms) + int(step_ms)


def mirrored(forward: numpy.ndarray, turn_ms: float, step_ms: int) -> numpy.ndarray:
    """``forward``, then its rows in reverse order at times mirrored about ``turn_ms``, each with its open and close exchanged."""
    import numpy

    turn = max(float(turn_ms), float(forward[-1, TIME_COLUMN]) + step_ms)
    backward = forward[::-1].copy()
    backward[:, TIME_COLUMN] = 2.0 * turn - backward[:, TIME_COLUMN] - step_ms
    backward[:, [OPEN_COLUMN, CLOSE_COLUMN]] = backward[:, [CLOSE_COLUMN, OPEN_COLUMN]]
    return numpy.concatenate([forward, backward])


def played_rows(
    rows: Sequence[Sequence[float]], path: Optional[PricePath], step_ms: int
) -> numpy.ndarray:
    """``rows`` as ``path_rows`` plays them before the noise: forward, then ``mirrored`` about ``path.turn_ms``; forward alone with no ``path``."""
    import numpy

    forward = numpy.asarray(rows, dtype=float)
    if path is None or not len(forward):
        return forward
    return mirrored(forward, path.turn_ms, step_ms)


def path_rows(
    rows: Sequence[Sequence[float]],
    path: PricePath,
    exchange_id: str,
    asset: str,
    step_ms: int,
) -> list:
    """``played_rows`` of ``rows`` on ``path``, each move scaled by ``factors``; empty where a price is at or under zero."""
    import numpy

    if not rows:
        return []
    played = played_rows(rows, path, step_ms)
    if not bool((played[:, PRICE_COLUMNS] > 0.0).all()):
        return []
    logs = numpy.log(played[:, PRICE_COLUMNS])
    first = logs[0, 0]
    scale = factors(len(played), path, market_seed(path, exchange_id, asset))
    moves = log_offsets(logs) * scale[:, None]
    ends = first + numpy.cumsum(moves[:, -1])
    starts = numpy.concatenate([[first], ends[:-1]])
    played[:, PRICE_COLUMNS] = numpy.exp(starts[:, None] + moves)
    held: list = played.tolist()
    return held


def log_offsets(logs: numpy.ndarray) -> numpy.ndarray:
    """Each row of ``logs`` less the last column of the row before it; the first row less its own first column."""
    import numpy

    return logs - numpy.concatenate([logs[:1, :1], logs[:-1, -1:]])


def factors(count: int, path: PricePath, seed: int) -> numpy.ndarray:
    """``count`` factors from ``seed``: 1 plus or minus a share drawn between ``path``'s two noise ends."""
    import numpy

    draws = numpy.random.default_rng(seed)
    shares = draws.uniform(path.low_pct, path.high_pct, count) / PERCENT
    signs = numpy.where(draws.random(count) < EVEN_ODDS, -1.0, 1.0)
    return 1.0 + signs * shares


def bounded(prices: numpy.ndarray) -> numpy.ndarray:
    """By row of ``prices``, open to close, whether its high is at or over its open and close and its low at or under them."""
    import numpy

    open_, high, low, close = (
        prices[:, column - OPEN_COLUMN]
        for column in (OPEN_COLUMN, HIGH_COLUMN, LOW_COLUMN, CLOSE_COLUMN)
    )
    return (high >= numpy.maximum(open_, close)) & (low <= numpy.minimum(open_, close))


def read_noise(
    plain: numpy.ndarray, held: numpy.ndarray, low_pct: float, high_pct: float
) -> tuple[NoiseReading, numpy.ndarray]:
    """``held``'s prices read against ``plain``'s, the same candles before the noise, and by candle whether its prices differ."""
    import numpy

    before, after = numpy.log(plain), numpy.log(held)
    count = len(before)
    if not count:
        return NoiseReading(), numpy.zeros(0, dtype=bool)
    rows = numpy.arange(count)
    plain_moves = log_offsets(before)
    widest = numpy.abs(plain_moves).argmax(axis=1)
    plain_move = plain_moves[rows, widest]
    noised_move = log_offsets(after)[rows, widest]
    carries = plain_move != 0.0
    ulp = numpy.finfo(float).eps * (
        numpy.abs(before).max(axis=1) + numpy.abs(after).max(axis=1)
    )
    divisor = numpy.where(carries, plain_move, 1.0)
    shares = numpy.abs(noised_move / divisor - 1.0) * PERCENT
    slack = ROUNDING_STEPS * ulp / numpy.abs(divisor) * PERCENT
    inside = (shares >= low_pct - slack) & (shares <= high_pct + slack)
    drift = (ROUNDING_STEPS + rows) * ulp
    differs = (numpy.abs(after - before) > drift[:, None]).any(axis=1)
    broken = 0
    if before.shape[1] == CLOSE_COLUMN - OPEN_COLUMN + 1:
        broken = int((bounded(plain) & ~bounded(held)).sum())
    read = shares[carries]
    reading = NoiseReading(
        candles=count,
        noised=int(carries.sum()),
        lowest_pct=float(read.min()) if read.size else 0.0,
        highest_pct=float(read.max()) if read.size else 0.0,
        outside=int((carries & ~inside).sum()),
        broken=broken,
    )
    return reading, differs


def rows_digest(rows: object) -> str:
    """The sha256 of ``rows`` as float64 bytes, row by row."""
    import numpy

    return hashlib.sha256(numpy.asarray(rows, dtype=float).tobytes()).hexdigest()


def file_digest(path: Path) -> str:
    """The sha256 of the file at ``path``, read in binary; ``UNREAD_DIGEST`` where it does not read."""
    held = hashlib.sha256()
    try:
        with path.open("rb") as tablet:
            for chunk in iter(lambda: tablet.read(DIGEST_CHUNK_BYTES), b""):
                held.update(chunk)
    except OSError:
        return UNREAD_DIGEST
    return held.hexdigest()


def tablet_digests(root: Path, names: Iterable[str]) -> dict[str, str]:
    """``file_digest`` of each of ``names`` under ``root``, by name."""
    return {name: file_digest(Path(root) / name) for name in sorted(set(names))}


def changed_files(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """Each name of ``before`` whose digest in ``after`` differs, in order."""
    return [name for name in sorted(before) if after.get(name) != before[name]]


def spread(bot_id: str, symbol: str, units: Sequence[float]) -> Optional[Spread]:
    """The ``Spread`` of ``units``, one path's end units each; None for none."""
    if not units:
        return None
    held = sorted(float(one) for one in units)
    return Spread(
        bot_id=str(bot_id),
        symbol=str(symbol),
        paths=len(held),
        lowest=held[0],
        middle=float(statistics.median(held)),
        highest=held[-1],
    )
