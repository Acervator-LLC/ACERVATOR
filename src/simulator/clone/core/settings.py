# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""Application settings with TOML persistence.

``AppSettings`` declares every persisted field and ``SettingsManager`` reads
and writes it under ``_DEFAULT_DIR``. ``_save`` writes ``settings.toml`` when
``_CAN_WRITE_TOML`` and ``settings.json`` otherwise. Every ``get`` and ``set``
holds one ``threading.RLock`` shared by every ``SettingsManager``.
"""

from __future__ import annotations

import json
import threading
from copy import deepcopy
from dataclasses import dataclass, field, fields, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from .sms_engine import SMSConfig
from .sound_engine import SoundConfig
from src.simulator.clone.bubble import simulator_home

try:
    import tomllib  # Python 3.11+

    _CAN_READ_TOML = True
except ImportError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]

        _CAN_READ_TOML = True
    except ImportError:
        _CAN_READ_TOML = False

try:
    import tomli_w

    _CAN_WRITE_TOML = True
except ImportError:
    _CAN_WRITE_TOML = False


class BotVisibility(str, Enum):
    ORDERBOOK = "orderbook"
    INTERNAL = "internal"


class VisualTheme(str, Enum):
    CYBERPUNK_DARK = "cyberpunk_dark"
    NEON_LIGHT = "neon_light"
    CLASSIC_TERMINAL = "classic_terminal"
    MINIMAL_MODERN = "minimal_modern"
    GLASS_METAL = "glass_metal"


@dataclass
class AIMonitorSettings:
    """Field defaults for the ``AppSettings.ai_monitor`` group."""

    api_key: str = ""
    interval_hours: float = 4.0
    connect_phrase: str = ""
    confirm_phrase: str = ""
    enabled: bool = False
    auto_handshake: bool = True
    log_feedback: bool = True


@dataclass
class ExchangeConfig:
    """One exchange entry in ``AppSettings.exchanges``.

    ``add_exchange`` stores this as a dict keyed by ``exchange_id``.
    """

    exchange_id: str = ""
    display_name: str = ""
    api_key_enc: str = ""
    api_secret_enc: str = ""
    # Set only for an exchange_id in ccxt_connector.PASSPHRASE_EXCHANGES.
    passphrase_enc: str = ""
    # The Model Context Protocol leg's own pair, which one venue holds beside a
    # typed key when its sectors reach two transports. Both end in _enc, so
    # CREDENTIAL_FIELDS carries them and add_exchange keeps an unwritten one.
    mcp_client_id_enc: str = ""
    mcp_bearer_enc: str = ""
    enabled: bool = True
    hardware_mode: bool = False  # True = credentials read from USB, not the vault
    hw_volume_serial: str = ""  # USB volume serial that holds .acervator_auth


#: Every ``ExchangeConfig`` field holding an encrypted token.
CREDENTIAL_FIELDS: tuple[str, ...] = tuple(
    one.name for one in fields(ExchangeConfig) if one.name.endswith("_enc")
)


#: The figure the phantom master box opens on. The store, the Settings page
#: and every bot wizard read this one name.
DEFAULT_ENABLE_PHANTOMS = True

#: The figure the higher-TF lock box opens on. The store, the Settings page,
#: every bot wizard and ``TimeframeCoordinator`` read this one name.
DEFAULT_LOCK_CANDLE_COUNT = 2

#: The ``AppSettings`` field the header's local total starts its currency at.
LOCAL_CURRENCY_SETTING = "local_currency"

#: The ``AppSettings`` field holding the name and email address the SEC asks readers to send.
SEC_CONTACT_SETTING = "sec_contact"

#: The ``AppSettings`` field holding the FRED API key the User tab saves.
FRED_API_KEY_SETTING = "fred_api_key"


@dataclass
class AppSettings:
    """Every field ``SettingsManager`` persists.

    ``_save`` writes this dataclass through ``asdict`` and ``_apply_dict``
    reads it back.
    """

    # schema_version bumps for a renamed or re-meant field, never for a new one.
    schema_version: int = 1

    username: str = ""
    # The fiat code the header's local total starts at;
    # header_strip_surface.settings_currency reads it.
    local_currency: str = "USD"
    # The contact stock_groups.sec_contact sends to the SEC; empty sends no request.
    sec_contact: str = ""
    # The key ata_asset_maps.fred_api_key sends to the FRED API; empty sends no request.
    fred_api_key: str = ""
    # main.py rewrites this with the running build's version at startup.
    app_version: str = ""

    exchanges: list[dict] = field(default_factory=list)  # asdict(ExchangeConfig)

    # Every bot wizard opens its target box on this; no Settings control writes it.
    default_target_balance: float = 200.0

    # Every bot wizard opens its visibility box on this; no Settings control writes it.
    bot_visibility: str = BotVisibility.ORDERBOOK.value

    # The asset class the header strip group last had active. _build_class_group
    # reads it at build; select_asset_class writes it on every press.
    active_asset_class: str = "crypto"

    theme: str = VisualTheme.CYBERPUNK_DARK.value
    # Empty leaves each theme's own accent painting. theme_engine.stored_accent
    # takes a hex colour here and refuses anything else.
    accent_color: str = ""

    ai_monitor: dict = field(default_factory=lambda: asdict(AIMonitorSettings()))

    # Indicator name -> voting weight. Empty means every indicator votes at the
    # figure ta_engine.DEFAULT_WEIGHTS declares for it.
    ta_indicator_weights: dict = field(default_factory=dict)

    # The wizard's phantom box opens on this. A bot's own enable_phantoms,
    # which bot_container writes per bot, is a separate value.
    default_enable_phantoms: bool = DEFAULT_ENABLE_PHANTOMS

    # 1d: the one size above the 1h ta_timeframe default every candle venue documents.
    default_phantom_timeframe: str = "1d"

    # The wizard's lock box opens on this. A bot's own lock_candle_count, held
    # by its TimeframeCoordinator, is a separate value.
    default_lock_candle_count: int = DEFAULT_LOCK_CANDLE_COUNT

    # The Sound page's nine switches and its volume.
    # sound_engine.sound_config_from_settings reads this group back.
    sound: dict = field(default_factory=lambda: asdict(SoundConfig()))

    # Every SMSConfig field the SMS page sets, seeded with asdict of its defaults.
    message_channels: dict = field(default_factory=lambda: asdict(SMSConfig()))

    # Topology proposal id -> the epoch second its dismissal lapses at.
    topology_dismissed_proposals: dict = field(default_factory=dict)

    # The Dynamic ReWire group; dynamic_rewire.settings_from reads it, empty meaning every default.
    dynamic_rewire: dict = field(default_factory=dict)


_DEFAULT_DIR = simulator_home() / ".acervator"

#: Each ``AppSettings`` field paired with the type its own default carries.
DECLARED_TYPES: dict[str, type] = {
    name: type(value) for name, value in asdict(AppSettings()).items()
}


def declared_type_holds(key: str, value: Any) -> bool:
    """Say whether *value* is a type the ``AppSettings`` field *key* declares.

    ``bool`` is refused where a number is declared, a whole number is
    admitted where ``float`` is, and a key ``AppSettings`` does not declare
    holds, leaving the refusal to ``SettingsManager.set``.
    """
    declared = DECLARED_TYPES.get(key)
    if declared is None:
        return True
    if declared is bool:
        return isinstance(value, bool)
    if declared is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if declared is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, declared)


class SettingsManager:
    """Thread-safe reader and writer for one ``AppSettings``.

    ``get`` and ``set`` address a top-level field. A dict field such as
    ``ai_monitor`` or ``ta_indicator_weights`` is read and written whole.
    """

    _lock = threading.RLock()

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        self._dir = config_dir or _DEFAULT_DIR
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path_toml = self._dir / "settings.toml"
        self._path_json = self._dir / "settings.json"
        self._settings = AppSettings()
        self._load()

    def get(self, key: str, default: Any = None) -> Any:
        """Return the ``AppSettings`` attribute named *key*, or *default*."""
        with self._lock:
            return getattr(self._settings, key, default)

    def set(self, key: str, value: Any) -> None:
        """Set the ``AppSettings`` attribute *key* and call ``_save``.

        A *key* that ``AppSettings`` does not declare raises ``KeyError`` and
        a *value* ``declared_type_holds`` refuses raises ``TypeError``.
        """
        with self._lock:
            if not hasattr(self._settings, key):
                raise KeyError(f"Unknown setting: {key}")
            if not declared_type_holds(key, value):
                raise TypeError(
                    f"Setting '{key}' takes "
                    f"{DECLARED_TYPES[key].__name__}, not "
                    f"{type(value).__name__}"
                )
            setattr(self._settings, key, value)
            self._save()

    def get_all(self) -> dict:
        """Return ``_settings`` as a dict; ``asdict`` deep-copies every value."""
        with self._lock:
            return asdict(self._settings)

    def reset_defaults(self) -> None:
        """Replace ``_settings`` with a fresh ``AppSettings`` and call ``_save``."""
        with self._lock:
            self._settings = AppSettings()
            self._save()

    def add_exchange(self, config: ExchangeConfig) -> None:
        """Store ``config``, keeping the place any entry sharing its id held.

        A ``CREDENTIAL_FIELDS`` token that ``config`` leaves empty keeps the
        token the stored entry carried, so re-adding a venue with the rows
        blank cannot erase credentials the operator never retyped.
        """
        with self._lock:
            entry = asdict(config)
            exchanges = list(self._settings.exchanges)
            at = -1
            for found, e in enumerate(exchanges):
                if e.get("exchange_id") == config.exchange_id:
                    at = found
                    break
            if at < 0:
                exchanges.append(entry)
            else:
                for name in CREDENTIAL_FIELDS:
                    if not entry.get(name):
                        entry[name] = exchanges[at].get(name, "")
                exchanges[at] = entry
            self._settings.exchanges = exchanges
            self._save()

    def get_exchange(self, exchange_id: str) -> Optional[dict]:
        with self._lock:
            for e in self._settings.exchanges:
                if e.get("exchange_id") == exchange_id:
                    return deepcopy(e)
            return None

    def list_exchanges(self) -> list[dict]:
        with self._lock:
            return deepcopy(self._settings.exchanges)

    def remove_exchange(self, exchange_id: str) -> None:
        with self._lock:
            self._settings.exchanges = [
                e
                for e in self._settings.exchanges
                if e.get("exchange_id") != exchange_id
            ]
            self._save()

    def _save(self) -> None:
        """Write ``asdict(_settings)`` to ``_path_toml`` when ``_CAN_WRITE_TOML``.

        Without ``tomli_w`` the same dict goes to ``_path_json``.
        """
        data = asdict(self._settings)
        if _CAN_WRITE_TOML:
            with open(self._path_toml, "wb") as f:
                tomli_w.dump(data, f)
        else:
            with open(self._path_json, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

    def _load(self) -> None:
        """Read ``_path_toml`` or ``_path_json`` into ``_settings``.

        A file whose ``schema_version`` is below ``AppSettings.schema_version``
        passes through ``_migrate`` first; a higher one is logged and dropped.
        """
        loaded: Optional[dict] = None
        source_path: Optional[Path] = None

        if _CAN_READ_TOML and self._path_toml.exists():
            with open(self._path_toml, "rb") as f:
                loaded = tomllib.load(f)
            source_path = self._path_toml
        elif self._path_json.exists():
            with open(self._path_json, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            source_path = self._path_json

        if loaded:
            current = AppSettings().schema_version
            disk_ver = int(loaded.get("schema_version", 0))
            if disk_ver > current:
                import logging as _logging

                _logging.getLogger(__name__).warning(
                    "Settings on disk have schema_version=%d, current=%d. "
                    "Running with defaults. Disk file preserved at %s.",
                    disk_ver,
                    current,
                    source_path,
                )
                return
            if disk_ver < current:
                loaded = self._migrate(loaded, disk_ver, current)
            self._apply_dict(loaded)

    def _migrate(self, data: dict, from_v: int, to_v: int) -> dict:
        """Apply each ``MIGRATIONS`` entry starting inside ``[from_v, to_v)``.

        Each applied entry stamps *data* with its own ``schema_version``.
        """
        for step_from, step_to, fn in self.MIGRATIONS:
            if from_v <= step_from < to_v:
                data = fn(data)
                data["schema_version"] = step_to
        return data

    # Triples of (from_version, to_version, callable), applied in order.
    MIGRATIONS: list[tuple[int, int, Any]] = []

    def _apply_dict(self, data: dict) -> None:
        """Copy every ``AppSettings`` field that *data* carries onto ``_settings``.

        A field absent from *data*, or one ``declared_type_holds`` refuses,
        keeps its ``AppSettings`` default and names *key* in the log.
        """
        import logging as _logging

        defaults = asdict(AppSettings())
        for key, default_val in defaults.items():
            if key not in data:
                continue
            if not declared_type_holds(key, data[key]):
                _logging.getLogger(__name__).warning(
                    "Settings kept the default for %s: the file holds %s, "
                    "the field takes %s.",
                    key,
                    type(data[key]).__name__,
                    DECLARED_TYPES[key].__name__,
                )
                setattr(self._settings, key, default_val)
                continue
            setattr(self._settings, key, data[key])
