"""GUI012 passes ``MONEY_PANEL_STYLE``, whose corner reads ``ThemeTokens.radius_md``."""

from src.gui.theme_engine import ThemeTokens

MONEY_PANEL_STYLE = (
    "MoneyPanel { border: 1px solid rgba(0,255,180,80); "
    f"border-radius: {ThemeTokens.radius_md}; padding: 0px; }}"
)

COUNTER_PANEL_STYLE = (
    "CounterPanel { border: 1px solid rgba(80,80,80,255); padding: 0px; }"
)
