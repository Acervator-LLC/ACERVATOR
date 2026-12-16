"""``MONEY_PANEL_STYLE`` and ``COUNTER_PANEL_STYLE`` style two sibling panels of one row.

GUI012 passes this file: ``MONEY_PANEL_STYLE`` reads ``ThemeTokens.radius_md``,
``COUNTER_PANEL_STYLE`` wears the theme's panel rule, and their borders differ
in colour alone.
"""

from src.gui.theme_engine import ThemeTokens

MONEY_PANEL_STYLE = (
    "MoneyPanel { border: 1px solid rgba(0,255,180,80); "
    f"border-radius: {ThemeTokens.radius_md}; padding: 0px; }}"
)

COUNTER_PANEL_STYLE = (
    "CounterPanel { border: 1px solid rgba(80,80,80,255); padding: 0px; }"
)
