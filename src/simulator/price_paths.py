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
CLOSE_COLUMN = 4
PRICE_COLUMNS = slice(OPEN_COLUMN, CLOSE_COLUMN + 1)

SETTING_REFUSED_FORMAT = (
    "a Back Test takes {least_paths} or more price paths and a noise range from "
    "{least:g} to {most:g} percent, its low end at or under its high end, not "
    "{count!r}, {low!r} and {high!r}"
)
UNREAD_DIGEST = ""


@dataclass(frozen=True)
class PathSetting:
    """What the user sets for a Back Test: its ``count`` of price paths and its noise range in percent."""

    count: int = DEFAULT_PATHS
    low_pct: float = DEFAULT_NOISE_LOW_PCT
    high_pct: float = DEFAULT_NOISE_HIGH_PCT


@dataclass(frozen=True)
class PricePath:
    """One path of a run: its ``number``, the run's ``seed``, the noise range and the ``turn_ms`` it plays backward from."""

    number: int
    seed: int
    low_pct: float
    high_pct: float
    turn_ms: int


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


def path_setting(count: object, low_pct: object, high_pct: object) -> PathSetting:
    """The ``PathSetting`` of ``count``, ``low_pct`` and ``high_pct``, or ``ValueError`` of ``SETTING_REFUSED_FORMAT``."""
    paths, low, high = count_of(count), percent_of(low_pct), percent_of(high_pct)
    if paths is not None and low is not None and high is not None and low <= high:
        return PathSetting(paths, low, high)
    raise ValueError(
        SETTING_REFUSED_FORMAT.format(
            least_paths=LEAST_PATHS,
            least=LEAST_NOISE_PCT,
            most=MOST_NOISE_PCT,
            count=count,
            low=low_pct,
            high=high_pct,
        )
    )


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


def path_rows(
    rows: Sequence[Sequence[float]],
    path: PricePath,
    exchange_id: str,
    asset: str,
    step_ms: int,
) -> list:
    """``rows`` forward, then backward from ``path.turn_ms`` with open and close exchanged, each move scaled by ``factors``; empty for a price at or under zero."""
    import numpy

    if not rows:
        return []
    forward = numpy.asarray(rows, dtype=float)
    if not bool((forward[:, PRICE_COLUMNS] > 0.0).all()):
        return []
    turn_ms = max(float(path.turn_ms), float(forward[-1, TIME_COLUMN]) + step_ms)
    backward = forward[::-1].copy()
    backward[:, TIME_COLUMN] = 2.0 * turn_ms - backward[:, TIME_COLUMN] - step_ms
    backward[:, [OPEN_COLUMN, CLOSE_COLUMN]] = backward[:, [CLOSE_COLUMN, OPEN_COLUMN]]
    played = numpy.concatenate([forward, backward])
    logs = numpy.log(played[:, PRICE_COLUMNS])
    closes = logs[:, -1]
    first = logs[0, 0]
    before = numpy.concatenate([[first], closes[:-1]])
    scale = factors(len(played), path, market_seed(path, exchange_id, asset))
    moves = (logs - before[:, None]) * scale[:, None]
    ends = first + numpy.cumsum(moves[:, -1])
    starts = numpy.concatenate([[first], ends[:-1]])
    played[:, PRICE_COLUMNS] = numpy.exp(starts[:, None] + moves)
    held: list = played.tolist()
    return held


def factors(count: int, path: PricePath, seed: int) -> numpy.ndarray:
    """``count`` factors from ``seed``: 1 plus or minus a share drawn between ``path``'s two noise ends."""
    import numpy

    draws = numpy.random.default_rng(seed)
    shares = draws.uniform(path.low_pct, path.high_pct, count) / PERCENT
    signs = numpy.where(draws.random(count) < EVEN_ODDS, -1.0, 1.0)
    return 1.0 + signs * shares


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
