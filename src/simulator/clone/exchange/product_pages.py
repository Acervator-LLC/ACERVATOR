"""``walk_pages`` and ``read_list`` read a venue's paged product list until it names no next page, each product once by id."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Container, Iterable
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)

#: Why a walk ended.
NO_PAGE_FOLLOWS = "the venue named no next page"
PAGE_FAILED = "a page failed"
PAGE_NAMED_TWICE = "the venue named one next page twice"
PAGES_RAN_OUT = "the page limit ran out"

#: One page, named by the page before it and "" for the first: its records and the next page's name.
AskPage = Callable[[str], Awaitable[tuple[list, str]]]

#: The records a venue answers for the named product ids.
AskIds = Callable[[list[str]], Awaitable[list]]


@dataclass
class PageWalk:
    """One walk: each product's id, the records ``held`` lacked, why it ended, pages, rows and a failed page's error."""

    seen: set[str] = field(default_factory=set)
    products: dict[str, Any] = field(default_factory=dict)
    ended: str = PAGES_RAN_OUT
    pages: int = 0
    rows: int = 0
    failure: Optional[BaseException] = None

    @property
    def complete(self) -> bool:
        """True where the walk ended at ``NO_PAGE_FOLLOWS``."""
        return self.ended == NO_PAGE_FOLLOWS


async def walk_pages(
    ask_page: AskPage,
    product_id: Callable[[Any], Any],
    pages_max: int,
    held: Container[str] = frozenset(),
) -> PageWalk:
    """Ask pages from the first until one names no next page, keeping the first record of each id ``held`` lacks."""
    walk = PageWalk()
    named_before: set[str] = set()
    asked = ""
    while walk.pages < pages_max:
        try:
            records, following = await ask_page(asked)
        except Exception as exc:
            walk.ended = PAGE_FAILED
            walk.failure = exc
            return walk
        walk.pages += 1
        walk.rows += len(records)
        for record in records:
            named = str(product_id(record) or "")
            if named and named not in walk.seen:
                walk.seen.add(named)
                if named not in held:
                    walk.products[named] = record
        if not following:
            walk.ended = NO_PAGE_FOLLOWS
            return walk
        if following in named_before:
            walk.ended = PAGE_NAMED_TWICE
            return walk
        named_before.add(following)
        asked = following
    return walk


@dataclass
class ListRead:
    """One read of a paged list: each product by its id, and whether every page and lookup answered."""

    products: dict[str, Any] = field(default_factory=dict)
    complete: bool = True
    walks: int = 0
    pages: int = 0
    rows: int = 0
    confirmed: int = 0
    gone: int = 0


async def read_list(
    label: str,
    ask_page: AskPage,
    product_id: Callable[[Any], Any],
    known: Iterable[str],
    ask_ids: AskIds,
    batches: Callable[[list[str]], list[list[str]]],
    pages_max: int,
    walks_max: int,
    kept: Callable[[Any], bool],
) -> ListRead:
    """Walk while a walk finds a ``kept`` product outside the read and ``known``, then ask ``known`` products no walk returned."""
    read = ListRead()
    held_before = {str(one) for one in known if one}
    while read.walks < walks_max:
        walk = await walk_pages(ask_page, product_id, pages_max, read.products)
        read.walks += 1
        read.pages += walk.pages
        read.rows += walk.rows
        fresh = sum(
            1
            for one, record in walk.products.items()
            if one not in held_before and kept(record)
        )
        read.products.update(walk.products)
        logger.info(
            "%s walk %d: %d pages, %d rows, %d products, %d new; %s",
            label,
            read.walks,
            walk.pages,
            walk.rows,
            len(walk.seen),
            fresh,
            walk.ended if walk.failure is None else f"{walk.ended}: {walk.failure}",
        )
        if not walk.complete:
            read.complete = False
            return read
        if not fresh:
            break
    missing = sorted(held_before - set(read.products))
    for batch in batches(missing):
        try:
            answered = await ask_ids(batch)
        except Exception as exc:
            logger.warning(
                "%s: %d products not asked by id: %s", label, len(batch), exc
            )
            read.complete = False
            return read
        named = set(batch)
        for record in answered:
            one = str(product_id(record) or "")
            if one in named and one not in read.products:
                read.products[one] = record
                read.confirmed += 1
    read.gone = len(missing) - read.confirmed
    logger.info(
        "%s: %d products, %d asked by id, %d answered, %d no longer listed",
        label,
        len(read.products),
        len(missing),
        read.confirmed,
        read.gone,
    )
    return read


__all__ = [
    "AskIds",
    "AskPage",
    "ListRead",
    "NO_PAGE_FOLLOWS",
    "PAGES_RAN_OUT",
    "PAGE_FAILED",
    "PAGE_NAMED_TWICE",
    "PageWalk",
    "read_list",
    "walk_pages",
]
