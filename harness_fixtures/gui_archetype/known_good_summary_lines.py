"""``cycle_health`` draws one window with no sibling: a summary as labelled lines.

GUI012 passes this file: each ``QFormLayout`` row holds a caption and a value,
so ``cycle_health`` draws no list of records.
"""

from __future__ import annotations

from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel

CYCLE_HEALTH = "Stack-Tranche Cycle Health"


def cycle_health(counts: list[tuple[str, str]]) -> QGroupBox:
    """Draw ``counts`` under ``CYCLE_HEALTH``, one caption and one value on each line."""
    box = QGroupBox(CYCLE_HEALTH)
    form = QFormLayout(box)
    for caption, value in counts:
        form.addRow(caption, QLabel(value))
    return box
