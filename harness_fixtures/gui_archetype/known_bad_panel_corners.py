"""``MONEY_PANEL_STYLE`` and ``COUNTER_PANEL_STYLE`` style two sibling panels of one row.

GUI012 refuses ``MONEY_PANEL_STYLE``: it sets a 4px corner of its own, where
``COUNTER_PANEL_STYLE`` wears the theme's ``QFrame[frameShape="6"]`` rule.
"""

MONEY_PANEL_STYLE = (
    "MoneyPanel { border: 1px solid rgba(0,255,180,80); "
    "border-radius: 4px; padding: 0px; }"
)

COUNTER_PANEL_STYLE = "CounterPanel { padding: 0px; }"
