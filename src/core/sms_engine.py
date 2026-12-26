"""
sms_engine.py - SMS notification system for trading events
============================================================
All network imports (smtplib, urllib, email) are lazy-loaded
inside methods to avoid AV heuristic triggers when bundled.

``SMSConfig`` carries every value the Settings SMS page sets and
``sms_config_from_settings`` reads the stored ``message_channels`` group into
one. The startup path pushes that config through ``update_config`` before any
fill. ``EVENT_SWITCHES`` pairs each event kind ``send`` accepts with the switch
that gates it, and ``notifications.EVENT_MESSAGE_KIND`` names those kinds for
its own alert events.
"""

from __future__ import annotations

from .safe_url import safe_urlopen
import logging
import math
import threading
import time
from dataclasses import dataclass, fields, replace
from datetime import datetime
from typing import Optional

from ..exchange.timeframes import CHART_TIMEFRAMES

logger = logging.getLogger("acervator.sms")

#: The ``AppSettings`` field this configuration is stored in. Every reader and
#: every log line takes the group's name from here.
SETTINGS_GROUP = "message_channels"

EMAIL_GATEWAY = "email_gateway"
TWILIO = "twilio"

#: Every value ``provider`` may hold. ``send`` tests ``TWILIO`` and routes
#: everything else through the email gateway.
PROVIDERS: tuple[str, ...] = (EMAIL_GATEWAY, TWILIO)

#: The ``delivery`` value that sends each message the moment ``send`` takes it.
IMMEDIATE = "immediate"

#: The batch intervals ``delivery`` may name, the candle sizes the Charts tab offers.
BATCH_INTERVALS: tuple[str, ...] = CHART_TIMEFRAMES

#: Every value ``delivery`` may hold.
DELIVERIES: tuple[str, ...] = (IMMEDIATE,) + BATCH_INTERVALS

#: Seconds in the span ``max_messages_per_hour`` counts messages over.
HOURLY_WINDOW_S = 3600

#: The longest ``Body`` Twilio's Message resource takes, in characters.
TWILIO_BODY_LIMIT = 1600

#: The thread a batch timer runs ``SMSEngine._send_batch`` on.
BATCH_THREAD = "sms-batch"

#: The first line of a batch message, and of each further message of one batch.
BATCH_HEAD_FORMAT = "[QAT {stamp}] {count} notices"
BATCH_MORE_FORMAT = "[QAT {stamp}]"

#: One notice of a batch: the time ``send`` took it, then its text.
BATCH_LINE_FORMAT = "{stamp} {message}"

EVENT_BUY_FILL = "buy_fill"
EVENT_SELL_FILL = "sell_fill"
EVENT_BOT_STATE = "bot_state"
EVENT_ERROR = "error"
EVENT_PL_THRESHOLD = "pl_threshold"
EVENT_BALANCE_WARNING = "balance_warning"
EVENT_CONNECTION = "connection"
EVENT_DAILY_SUMMARY = "daily_summary"
EVENT_CONSENSUS_FLIP = "consensus_flip"
EVENT_SPREAD = "spread"
EVENT_RISK_WARNING = "risk_warning"

#: Each event kind ``send`` accepts, and the ``SMSConfig`` switch that gates it.
#: ``notifications.EVENT_MESSAGE_KIND`` names these constants for its own alert
#: events, so a kind this engine holds no switch for cannot be spelled there.
EVENT_SWITCHES: dict[str, str] = {
    EVENT_BUY_FILL: "notify_buy_fills",
    EVENT_SELL_FILL: "notify_sell_fills",
    EVENT_BOT_STATE: "notify_bot_state_changes",
    EVENT_ERROR: "notify_errors",
    EVENT_PL_THRESHOLD: "notify_pl_threshold",
    EVENT_BALANCE_WARNING: "notify_balance_warning",
    EVENT_CONNECTION: "notify_connection_status",
    EVENT_DAILY_SUMMARY: "notify_daily_summary",
    EVENT_CONSENSUS_FLIP: "notify_consensus_flip",
    EVENT_SPREAD: "notify_spread_detected",
    EVENT_RISK_WARNING: "notify_risk_warning",
}


@dataclass
class SMSConfig:
    enabled: bool = False
    provider: str = EMAIL_GATEWAY
    phone_number: str = ""
    twilio_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    carrier: str = ""
    gateway_email: str = ""
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    notify_buy_fills: bool = True
    notify_sell_fills: bool = True
    notify_bot_state_changes: bool = True
    notify_errors: bool = True
    notify_pl_threshold: bool = False
    pl_threshold_amount: float = 100.0
    notify_balance_warning: bool = False
    notify_connection_status: bool = False
    notify_daily_summary: bool = False
    notify_consensus_flip: bool = False
    notify_spread_detected: bool = False
    notify_risk_warning: bool = False
    max_messages_per_hour: int = 20
    cooldown_seconds: int = 30
    delivery: str = IMMEDIATE


CARRIER_GATEWAYS = {
    "AT&T": "{number}@txt.att.net",
    "T-Mobile": "{number}@tmomail.net",
    "Verizon": "{number}@vtext.com",
    "Sprint": "{number}@messaging.sprintpcs.com",
    "US Cellular": "{number}@email.uscc.net",
    "Cricket": "{number}@sms.cricketwireless.net",
    "Boost": "{number}@sms.myboostmobile.com",
    "Metro PCS": "{number}@mymetropcs.com",
    "Google Fi": "{number}@msg.fi.google.com",
    "Other (Manual)": "",
}

PROVIDER_FIELD = "provider"
CARRIER_FIELD = "carrier"
DELIVERY_FIELD = "delivery"

#: A field whose value must be one of a fixed set, and the set it may hold.
#: A field added to SMSConfig that offers a choice needs one entry here.
CHOICE_FIELDS: dict[str, tuple[str, ...]] = {
    PROVIDER_FIELD: PROVIDERS,
    CARRIER_FIELD: ("",) + tuple(CARRIER_GATEWAYS),
    DELIVERY_FIELD: DELIVERIES,
}

#: A North American number, and the country digit a gateway address drops.
NATIONAL_DIGITS = 10
COUNTRY_DIGIT = "1"

#: The closed range each numeric field may hold. The Settings SMS page reads
#: this mapping for its own spin-box ranges, so the two cannot disagree.
FIELD_BOUNDS: dict[str, tuple[float, float]] = {
    "smtp_port": (1, 65535),
    "pl_threshold_amount": (1.0, 100000.0),
    "max_messages_per_hour": (1, 100),
    "cooldown_seconds": (5, 300),
}

_BUILT = SMSConfig()

#: Each field class, taken off the dataclass defaults so none can drift.
SMS_SWITCHES: tuple[str, ...] = tuple(
    one.name for one in fields(SMSConfig) if isinstance(getattr(_BUILT, one.name), bool)
)
SMS_NUMBERS: tuple[str, ...] = tuple(
    one.name for one in fields(SMSConfig) if one.name in FIELD_BOUNDS
)
SMS_TEXTS: tuple[str, ...] = tuple(
    one.name
    for one in fields(SMSConfig)
    if isinstance(getattr(_BUILT, one.name), str) and one.name not in CHOICE_FIELDS
)


def gateway_address(carrier: str, number: str) -> str:
    """The carrier gateway address ``number`` is reached at, or '' for none.

    ``CARRIER_GATEWAYS`` holds one template per carrier, and a gateway takes the
    national digits alone, so ``COUNTRY_DIGIT`` is dropped from eleven digits.
    """
    template = CARRIER_GATEWAYS.get(carrier, "")
    if not template:
        return ""
    digits = "".join(one for one in str(number) if one.isdigit())
    if len(digits) == NATIONAL_DIGITS + 1 and digits.startswith(COUNTRY_DIGIT):
        digits = digits[1:]
    if len(digits) != NATIONAL_DIGITS:
        return ""
    return template.format(number=digits)


def _clock_text(moment: float) -> str:
    """``moment`` as the local hours, minutes and seconds a message prints."""
    return datetime.fromtimestamp(moment).strftime("%H:%M:%S")


def batch_messages(
    queued: list[tuple[float, str]], now: float, limit: Optional[int]
) -> list[tuple[str, int]]:
    """Each message one batch of ``queued`` sends at ``now``, with its notice count, none past ``limit``."""
    if not queued:
        return []
    stamp = _clock_text(now)
    head = BATCH_HEAD_FORMAT.format(stamp=stamp, count=len(queued))
    messages: list[tuple[str, int]] = []
    held: list[str] = []
    for taken, text in queued:
        line = BATCH_LINE_FORMAT.format(stamp=_clock_text(taken), message=text)
        grown = "\n".join([head, *held, line])
        if held and limit is not None and len(grown) > limit:
            messages.append(("\n".join([head, *held]), len(held)))
            head = BATCH_MORE_FORMAT.format(stamp=stamp)
            held = [line]
        else:
            held.append(line)
    messages.append(("\n".join([head, *held]), len(held)))
    return messages


def _refused(name: str, value: object, why: str) -> None:
    """Name the stored value the engine dropped, with ``why`` it was dropped."""
    logger.warning("%s %s=%r %s; default kept", SETTINGS_GROUP, name, value, why)


def _taken_number(name: str, value: object) -> Optional[float]:
    """``value`` as a number inside ``FIELD_BOUNDS[name]``, or None when refused."""
    if isinstance(value, bool):
        _refused(name, value, "is not a number")
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        _refused(name, value, "is not a number")
        return None
    if not math.isfinite(number):
        _refused(name, value, "is not a finite number")
        return None
    low, high = FIELD_BOUNDS[name]
    if not low <= number <= high:
        _refused(name, value, "is out of range")
        return None
    return number


def sms_config_from_settings(stored: Optional[dict]) -> SMSConfig:
    """The message configuration, with every entry ``message_channels`` carries.

    A value the engine cannot use is dropped with a warning: ``send`` compares
    ``max_messages_per_hour`` and ``cooldown_seconds`` against a clock outside
    its own guard, a switch is read for truth, and a value outside its
    ``CHOICE_FIELDS`` set reaches the email gateway silently. Nothing here
    composes ``gateway_email``; the Carrier row on the page does that.
    """
    taken = SMSConfig()
    for name, value in (stored or {}).items():
        if name in SMS_SWITCHES:
            if isinstance(value, bool):
                setattr(taken, name, value)
            else:
                _refused(name, value, "is not on or off")
            continue
        if name in SMS_NUMBERS:
            number = _taken_number(name, value)
            if number is not None:
                whole = not isinstance(getattr(_BUILT, name), float)
                setattr(taken, name, int(number) if whole else number)
            continue
        if name in CHOICE_FIELDS:
            if value in CHOICE_FIELDS[name]:
                setattr(taken, name, str(value))
            else:
                _refused(name, value, "is not offered")
            continue
        if name in SMS_TEXTS:
            if isinstance(value, str):
                setattr(taken, name, value)
            else:
                _refused(name, value, "is not text")
            continue
        logger.warning("%s %r is not a message setting; ignored", SETTINGS_GROUP, name)
    return taken


class SMSEngine:

    def __init__(self, config: Optional[SMSConfig] = None):
        self._config = config or SMSConfig()
        self._send_count = 0
        self._last_send_time = 0.0
        self._hourly_count = 0
        self._hour_start = 0.0
        self._lock = threading.RLock()
        self._queued: list[tuple[float, str]] = []
        self._batch_timer: Optional[threading.Timer] = None
        self._batch_due_s = 0.0

    def update_config(self, config: SMSConfig) -> None:
        """Take ``config``; a queue it no longer batches goes at once, and SMS off drops the queue."""
        with self._lock:
            before = self._config.delivery
            self._config = config
            if not self._queued:
                return
            if not config.enabled:
                self._drop_queue("off")
            elif config.delivery == IMMEDIATE:
                self._arm_batch(time.time())
            elif config.delivery != before:
                self._arm_batch(self._interval_end(time.time()))

    def set_phone_number(self, phone: str) -> None:
        """Set the destination number, keeping every other stored value.

        The Notifications and Alerts tab writes the number through here, so the
        number it sets and the number ``Settings > SMS`` stores are one field.
        """
        self._config = replace(self._config, phone_number=str(phone))

    def send(self, message: str, event_type: str) -> bool:
        """Send *message*, or queue it for the ``delivery`` batch, while the ``EVENT_SWITCHES`` switch ``event_type`` names is on."""
        with self._lock:
            if not self._config.enabled:
                logger.debug("%s off; %s not sent", SETTINGS_GROUP, event_type)
                return False

            switch = EVENT_SWITCHES.get(event_type)
            if switch is None:
                logger.warning(
                    "%s holds no switch for event kind %r; not sent",
                    SETTINGS_GROUP,
                    event_type,
                )
                return False
            if not getattr(self._config, switch):
                logger.debug(
                    "%s %s off; %s not sent", SETTINGS_GROUP, switch, event_type
                )
                return False

            now = time.time()
            if self._config.delivery != IMMEDIATE:
                self._queued.append((now, message))
                self._arm_batch(self._interval_end(now))
                return True
            if not self._limits_admit(now, gap=True):
                return False
            return self._deliver(f"[QAT {_clock_text(now)}] {message}", now)

    def send_queued(self) -> None:
        """Send what the queue holds now, inside the hour's limit; ``main`` calls it at shutdown."""
        with self._lock:
            self._cancel_batch()
            self._send_queue(gap=False)
            if self._queued:
                self._drop_queue("past the hour's limit at shutdown")

    def _limits_admit(self, now: float, gap: bool) -> bool:
        """True while ``max_messages_per_hour`` has room and, where ``gap`` asks, ``cooldown_seconds`` has passed."""
        if now - self._hour_start >= HOURLY_WINDOW_S:
            self._hourly_count = 0
            self._hour_start = now
        if self._hourly_count >= self._config.max_messages_per_hour:
            return False
        return not gap or now - self._last_send_time >= self._config.cooldown_seconds

    def _deliver(self, text: str, now: float) -> bool:
        """Hand ``text`` to the ``provider`` route, and count it once the provider takes it."""
        try:
            if self._config.provider == TWILIO:
                success = self._send_twilio(text)
            else:
                success = self._send_email_gateway(text)
        except Exception as exc:
            logger.error("SMS send failed: %s", exc)
            return False
        if success:
            self._send_count += 1
            self._hourly_count += 1
            self._last_send_time = now
        return success

    def _interval_end(self, now: float) -> float:
        """The first end of a ``delivery`` interval on the UTC grid after ``now``."""
        from ..exchange.data_pool import TF_SECONDS
        from ..exchange.fleet_clock import next_boundary

        return next_boundary(now, float(TF_SECONDS[self._config.delivery]))

    def _retry_due(self, now: float) -> float:
        """When a queue a limit refused is tried again: its next interval end, or when that limit lapses."""
        if self._config.delivery != IMMEDIATE:
            return self._interval_end(now)
        if self._hourly_count >= self._config.max_messages_per_hour:
            return self._hour_start + HOURLY_WINDOW_S
        return self._last_send_time + self._config.cooldown_seconds

    def _arm_batch(self, due_s: float) -> None:
        """Run ``_send_batch`` at ``due_s``, unless a run is already set for that moment or sooner."""
        if self._batch_timer is not None and self._batch_due_s <= due_s:
            return
        self._cancel_batch()
        timer = threading.Timer(max(0.0, due_s - time.time()), self._send_batch)
        timer.daemon = True
        timer.name = BATCH_THREAD
        self._batch_timer = timer
        self._batch_due_s = due_s
        timer.start()

    def _cancel_batch(self) -> None:
        """Stop ``_batch_timer``, where one waits."""
        if self._batch_timer is not None:
            self._batch_timer.cancel()
            self._batch_timer = None

    def _send_batch(self) -> None:
        """Send the queue at the time ``_arm_batch`` set, on ``BATCH_THREAD``."""
        with self._lock:
            if self._batch_timer is threading.current_thread():
                self._batch_timer = None
            self._send_queue(gap=True)

    def _send_queue(self, gap: bool) -> None:
        """Send each ``batch_messages`` message of the queue; what a limit refuses waits for ``_retry_due``."""
        if not self._queued:
            return
        if not self._config.enabled:
            self._drop_queue("off")
            return
        now = time.time()
        if not self._limits_admit(now, gap):
            self._arm_batch(self._retry_due(now))
            return
        limit = TWILIO_BODY_LIMIT if self._config.provider == TWILIO else None
        for text, count in batch_messages(self._queued, now, limit):
            if not self._limits_admit(now, gap=False):
                break
            if not self._deliver(text, now):
                logger.error(
                    "%s provider refused a batch of %d notices; dropped",
                    SETTINGS_GROUP,
                    count,
                )
            del self._queued[:count]
        if self._queued:
            self._arm_batch(self._retry_due(now))

    def _drop_queue(self, why: str) -> None:
        """Empty the queue, naming how many notices went and ``why``."""
        logger.warning(
            "%s %s; %d queued notices dropped", SETTINGS_GROUP, why, len(self._queued)
        )
        self._queued.clear()
        self._cancel_batch()

    def _send_twilio(self, message: str) -> bool:
        try:
            import urllib.request
            import urllib.parse
            import base64

            url = f"https://api.twilio.com/2010-04-01/Accounts/{self._config.twilio_sid}/Messages.json"
            data = urllib.parse.urlencode(
                {
                    "To": self._config.phone_number,
                    "From": self._config.twilio_from_number,
                    "Body": message,
                }
            ).encode()
            auth = base64.b64encode(
                f"{self._config.twilio_sid}:{self._config.twilio_auth_token}".encode()
            ).decode()
            req = urllib.request.Request(url, data=data, method="POST")
            req.add_header("Authorization", f"Basic {auth}")
            with safe_urlopen(req, timeout=10) as resp:
                return resp.status == 201
        except Exception as exc:
            logger.error("Twilio send failed: %s", exc)
            return False

    def _send_email_gateway(self, message: str) -> bool:
        if not self._config.gateway_email or not self._config.smtp_username:
            return False
        try:
            import smtplib
            from email.message import EmailMessage

            msg = EmailMessage()
            msg["From"] = self._config.smtp_username
            msg["To"] = self._config.gateway_email
            msg["Subject"] = ""
            msg.set_content(message)

            with smtplib.SMTP(
                self._config.smtp_server, self._config.smtp_port, timeout=10
            ) as server:
                server.starttls()
                server.login(self._config.smtp_username, self._config.smtp_password)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.error("Email gateway send failed: %s", exc)
            return False

    def get_stats(self) -> dict:
        return {
            "total_sent": self._send_count,
            "hourly_sent": self._hourly_count,
            "hourly_limit": self._config.max_messages_per_hour,
            "enabled": self._config.enabled,
        }


_global_sms: Optional[SMSEngine] = None


def get_sms_engine() -> SMSEngine:
    global _global_sms
    if _global_sms is None:
        _global_sms = SMSEngine()
    return _global_sms
