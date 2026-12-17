"""The Paper Trader's Extractor-bot table.

``PaperExtractorBotTable`` is ``ExtractorBotTable`` under the Paper Trader's name.
"""

from __future__ import annotations

try:
    from ..widgets.extractor_bot_table import ExtractorBotTable

    _HAS_QT = True
except ImportError:
    _HAS_QT = False


if _HAS_QT:

    class PaperExtractorBotTable(ExtractorBotTable):
        """``ExtractorBotTable`` as ``PaperExchangeTab`` builds it for Paper venues."""
