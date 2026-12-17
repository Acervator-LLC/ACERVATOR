"""The Simulator's Extractor-bot table.

``SimExtractorBotTable`` is ``ExtractorBotTable`` under the Simulator's name.
"""

from __future__ import annotations

try:
    from ..widgets.extractor_bot_table import ExtractorBotTable

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class SimExtractorBotTable(ExtractorBotTable):
        """``ExtractorBotTable`` as ``SimExchangeTab`` builds it for Sim venues."""
