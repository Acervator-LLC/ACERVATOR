"""``NotificationManager.send`` admits each ``AlertEvent`` under its ``AlertRule`` and runs its channels on ``ALERT_THREAD``."""

from __future__ import annotations

from .safe_url import safe_urlopen
import logging
import queue
import threading
import time
from dataclasses import dataclass, field, replace
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Optional

from .emit_contracts import FILL_TOPIC, FillShapeError, SettledFill, read_settled_fill
from .sms_engine import (
    EVENT_BALANCE_WARNING,
    EVENT_BOT_STATE,
    EVENT_BUY_FILL,
    EVENT_CONNECTION,
    EVENT_CONSENSUS_FLIP,
    EVENT_DAILY_SUMMARY,
    EVENT_ERROR,
    EVENT_PL_THRESHOLD,
    EVENT_RISK_WARNING,
    EVENT_SELL_FILL,
    EVENT_SPREAD,
    HOURLY_WINDOW_S,
)

if TYPE_CHECKING:
    from ..trading.indicators.types import SignalDirection

logger = logging.getLogger("acervator.notifications")

BUY_SIDE = "BUY"
SELL_SIDE = "SELL"

#: The thread every admitted alert's channels run on, oldest first.
ALERT_THREAD = "alert-delivery"

#: The bus topics ``BotContainer`` emits as a bot starts, stops and fails a tick.
BOT_STARTED_TOPIC = "bot.started"
BOT_STOPPED_TOPIC = "bot.stopped"
BOT_ERROR_TOPIC = "bot.error"


class AlertChannel(Enum):
    IN_APP = auto()
    TELEGRAM = auto()
    SMS = auto()
    SOUND = auto()


class AlertPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertEvent(Enum):
    """Events that can trigger notifications."""

    BOT_STARTED = "bot_started"
    BOT_STOPPED = "bot_stopped"
    BOT_ERROR = "bot_error"
    BOT_PAUSED_BY_RISK = "bot_paused_by_risk"
    BUY_FILLED = "buy_filled"
    SELL_FILLED = "sell_filled"
    PNL_MILESTONE = "pnl_milestone"
    DRAWDOWN_WARNING = "drawdown_warning"
    RISK_WARNING = "risk_warning"
    TA_CONSENSUS_FLIP = "ta_consensus_flip"
    SPREAD_DETECTED = "spread_detected"
    CONNECTION_LOST = "connection_lost"
    CONNECTION_RESTORED = "connection_restored"
    API_ERROR = "api_error"
    LOW_BALANCE = "low_balance"
    DAILY_SUMMARY = "daily_summary"


#: The ``sms_engine`` event kind each alert event reports, which is the switch
#: the operator ticks for it on ``Settings > SMS``. An event listed here routes
#: to the message channels; one left out reaches the in-app spool and the sound
#: engine alone. The kinds are imported rather than spelled, so a kind the
#: engine holds no switch for cannot be written here.
EVENT_MESSAGE_KIND: dict[AlertEvent, str] = {
    AlertEvent.BUY_FILLED: EVENT_BUY_FILL,
    AlertEvent.SELL_FILLED: EVENT_SELL_FILL,
    AlertEvent.BOT_STARTED: EVENT_BOT_STATE,
    AlertEvent.BOT_STOPPED: EVENT_BOT_STATE,
    AlertEvent.BOT_ERROR: EVENT_BOT_STATE,
    AlertEvent.BOT_PAUSED_BY_RISK: EVENT_BOT_STATE,
    AlertEvent.PNL_MILESTONE: EVENT_PL_THRESHOLD,
    AlertEvent.DRAWDOWN_WARNING: EVENT_PL_THRESHOLD,
    AlertEvent.RISK_WARNING: EVENT_RISK_WARNING,
    AlertEvent.TA_CONSENSUS_FLIP: EVENT_CONSENSUS_FLIP,
    AlertEvent.SPREAD_DETECTED: EVENT_SPREAD,
    AlertEvent.CONNECTION_LOST: EVENT_CONNECTION,
    AlertEvent.CONNECTION_RESTORED: EVENT_CONNECTION,
    AlertEvent.API_ERROR: EVENT_ERROR,
    AlertEvent.LOW_BALANCE: EVENT_BALANCE_WARNING,
    AlertEvent.DAILY_SUMMARY: EVENT_DAILY_SUMMARY,
}

#: The channels every event reaches, before its own message pairing is read.
BASE_CHANNELS: tuple[AlertChannel, ...] = (AlertChannel.IN_APP,)

#: The channels an event ``EVENT_MESSAGE_KIND`` pairs reaches on top of those.
MESSAGE_CHANNELS: tuple[AlertChannel, ...] = (AlertChannel.TELEGRAM, AlertChannel.SMS)

#: The ``extra`` an event asking for the alert sound passes.
SOUND_EXTRA: tuple[AlertChannel, ...] = (AlertChannel.SOUND,)

#: Seconds between two fill alerts of one side. The engine's own
#: ``cooldown_seconds`` and ``max_messages_per_hour`` bound the messages again.
FILL_COOLDOWN_S = 10.0


#: The title each fill alert carries, as the message and the history row read it.
FILL_TITLES: dict[AlertEvent, str] = {
    AlertEvent.BUY_FILLED: "Buy filled",
    AlertEvent.SELL_FILLED: "Sell filled",
}

#: The fill alert each ``FILL_TOPIC`` side raises.
FILL_SIDE_EVENTS: dict[str, AlertEvent] = {
    BUY_SIDE: AlertEvent.BUY_FILLED,
    SELL_SIDE: AlertEvent.SELL_FILLED,
}

#: The alert each bot state topic raises.
BOT_STATE_TOPICS: dict[str, AlertEvent] = {
    BOT_STARTED_TOPIC: AlertEvent.BOT_STARTED,
    BOT_STOPPED_TOPIC: AlertEvent.BOT_STOPPED,
    BOT_ERROR_TOPIC: AlertEvent.BOT_ERROR,
}

#: The title each bot state alert carries, naming the bot's market.
BOT_STATE_TITLE_FORMATS: dict[AlertEvent, str] = {
    AlertEvent.BOT_STARTED: "Bot started: {market}",
    AlertEvent.BOT_STOPPED: "Bot stopped: {market}",
    AlertEvent.BOT_ERROR: "Bot error: {market}",
}

#: The message a start or a stop carries; a ``BOT_ERROR`` carries the error itself.
BOT_STATE_WORDS: dict[AlertEvent, str] = {
    AlertEvent.BOT_STARTED: "Trading loop started on {venue}.",
    AlertEvent.BOT_STOPPED: "Trading loop stopped on {venue}.",
}

#: The title a risk alert's notice carries, naming the rule that raised it.
RISK_TITLE_FORMAT = "Risk: {rule}"

#: The titles ``send_api_error`` and ``send_low_balance`` give their alerts.
API_ERROR_TITLE_FORMAT = "{venue} API error"
LOW_BALANCE_TITLE_FORMAT = "Low balance: {market}"

#: The title ``check_daily_summary`` gives a day, its date written by ``DAY_FORMAT``.
DAILY_SUMMARY_TITLE_FORMAT = "Daily summary: {day}"
DAY_FORMAT = "%Y-%m-%d"

#: The title and the words ``note_consensus`` gives one bot's turned vote.
CONSENSUS_FLIP_TITLE_FORMAT = "TA consensus flip: {market}"
CONSENSUS_FLIP_WORDS_FORMAT = "{held} to {landed} at confidence {confidence:.2f}"

#: The title ``send_spread_detected`` gives its alert.
SPREAD_TITLE_FORMAT = "Spread detected: {subject}"


def fill_alert_event(side: Any) -> Optional[AlertEvent]:
    """The alert one fill's side raises, or None for a side no event names."""
    return FILL_SIDE_EVENTS.get(str(side or "").upper())


def risk_alert_event(alert: Any) -> AlertEvent:
    """``DRAWDOWN_WARNING`` for a ``RiskAlert`` whose ``is_drawdown`` holds, else ``RISK_WARNING``."""
    if getattr(alert, "is_drawdown", False):
        return AlertEvent.DRAWDOWN_WARNING
    return AlertEvent.RISK_WARNING


def fill_message(fill: SettledFill) -> str:
    """One ``SettledFill`` as the message channels print it: kind, units, price and
    its ``usd``.
    """
    kind = str(fill.type or "FILL")
    units = _as_number(fill.amount)
    price = _as_number(fill.price)
    usd = _as_number(fill.usd)
    return f"{kind}: {units:.6f} units at ${price:,.8f}, ${usd:,.2f}"


def _as_number(value: Any) -> float:
    """``value`` as a float, or 0.0 when it is not a number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def message_kind(event: AlertEvent) -> Optional[str]:
    """The ``sms_engine`` event kind *event* reports, or None for none."""
    return EVENT_MESSAGE_KIND.get(event)


def message_channels_for(
    event: AlertEvent, extra: tuple[AlertChannel, ...] = ()
) -> list[AlertChannel]:
    """The channels *event* reaches, with ``MESSAGE_CHANNELS`` when it is paired.

    ``DEFAULT_RULES`` builds every channel list through here, so an event that
    reports a message kind cannot be declared without the channels that carry
    it, and ``extra`` adds the sound channel where an event asks for one.
    """
    taken = list(BASE_CHANNELS) + list(extra)
    if message_kind(event) is not None:
        taken += [one for one in MESSAGE_CHANNELS if one not in taken]
    return taken


def consensus_turn(
    held: Optional[SignalDirection], landed: SignalDirection
) -> tuple[Optional[SignalDirection], bool]:
    """The side ``landed`` leaves held after ``held``, and whether it lands opposite; NEUTRAL keeps ``held``."""
    from ..trading.indicators.types import SignalDirection

    if landed is SignalDirection.NEUTRAL:
        return held, False
    return landed, held is not None and held is not landed


@dataclass
class AlertRule:
    """Maps an event to notification channels."""

    event: AlertEvent
    enabled: bool = True
    channels: list[AlertChannel] = field(default_factory=lambda: [AlertChannel.IN_APP])
    priority: AlertPriority = AlertPriority.MEDIUM
    cooldown_seconds: float = 60
    last_sent: float = 0.0


@dataclass
class Notification:
    """A single notification record."""

    timestamp: float
    event: AlertEvent
    priority: AlertPriority
    title: str
    message: str
    channels_sent: list[str] = field(default_factory=list)
    acknowledged: bool = False


class NotificationManager:
    """
    Central notification hub. Routes alerts to configured channels.
    """

    DEFAULT_RULES = {
        AlertEvent.BOT_STARTED: AlertRule(
            event=AlertEvent.BOT_STARTED,
            channels=message_channels_for(AlertEvent.BOT_STARTED),
            priority=AlertPriority.LOW,
        ),
        AlertEvent.BOT_STOPPED: AlertRule(
            event=AlertEvent.BOT_STOPPED,
            channels=message_channels_for(AlertEvent.BOT_STOPPED),
            priority=AlertPriority.MEDIUM,
        ),
        AlertEvent.BOT_ERROR: AlertRule(
            event=AlertEvent.BOT_ERROR,
            channels=message_channels_for(AlertEvent.BOT_ERROR, SOUND_EXTRA),
            priority=AlertPriority.HIGH,
        ),
        AlertEvent.BOT_PAUSED_BY_RISK: AlertRule(
            event=AlertEvent.BOT_PAUSED_BY_RISK,
            channels=message_channels_for(AlertEvent.BOT_PAUSED_BY_RISK, SOUND_EXTRA),
            priority=AlertPriority.CRITICAL,
            cooldown_seconds=0,
        ),
        AlertEvent.BUY_FILLED: AlertRule(
            event=AlertEvent.BUY_FILLED,
            channels=message_channels_for(AlertEvent.BUY_FILLED),
            priority=AlertPriority.LOW,
            cooldown_seconds=FILL_COOLDOWN_S,
        ),
        AlertEvent.SELL_FILLED: AlertRule(
            event=AlertEvent.SELL_FILLED,
            channels=message_channels_for(AlertEvent.SELL_FILLED),
            priority=AlertPriority.LOW,
            cooldown_seconds=FILL_COOLDOWN_S,
        ),
        AlertEvent.PNL_MILESTONE: AlertRule(
            event=AlertEvent.PNL_MILESTONE,
            channels=message_channels_for(AlertEvent.PNL_MILESTONE),
            priority=AlertPriority.MEDIUM,
            cooldown_seconds=3600,
        ),
        AlertEvent.DRAWDOWN_WARNING: AlertRule(
            event=AlertEvent.DRAWDOWN_WARNING,
            channels=message_channels_for(AlertEvent.DRAWDOWN_WARNING, SOUND_EXTRA),
            priority=AlertPriority.HIGH,
            cooldown_seconds=0,
        ),
        AlertEvent.RISK_WARNING: AlertRule(
            event=AlertEvent.RISK_WARNING,
            channels=message_channels_for(AlertEvent.RISK_WARNING),
            priority=AlertPriority.HIGH,
            cooldown_seconds=0,
        ),
        AlertEvent.TA_CONSENSUS_FLIP: AlertRule(
            event=AlertEvent.TA_CONSENSUS_FLIP,
            channels=message_channels_for(AlertEvent.TA_CONSENSUS_FLIP),
            priority=AlertPriority.MEDIUM,
            cooldown_seconds=300,
        ),
        AlertEvent.SPREAD_DETECTED: AlertRule(
            event=AlertEvent.SPREAD_DETECTED,
            channels=message_channels_for(AlertEvent.SPREAD_DETECTED),
            priority=AlertPriority.LOW,
            cooldown_seconds=120,
        ),
        AlertEvent.CONNECTION_LOST: AlertRule(
            event=AlertEvent.CONNECTION_LOST,
            channels=message_channels_for(AlertEvent.CONNECTION_LOST, SOUND_EXTRA),
            priority=AlertPriority.HIGH,
        ),
        AlertEvent.CONNECTION_RESTORED: AlertRule(
            event=AlertEvent.CONNECTION_RESTORED,
            channels=message_channels_for(AlertEvent.CONNECTION_RESTORED),
            priority=AlertPriority.MEDIUM,
        ),
        AlertEvent.API_ERROR: AlertRule(
            event=AlertEvent.API_ERROR,
            channels=message_channels_for(AlertEvent.API_ERROR),
            priority=AlertPriority.HIGH,
            cooldown_seconds=HOURLY_WINDOW_S,
        ),
        AlertEvent.LOW_BALANCE: AlertRule(
            event=AlertEvent.LOW_BALANCE,
            channels=message_channels_for(AlertEvent.LOW_BALANCE),
            priority=AlertPriority.HIGH,
            cooldown_seconds=HOURLY_WINDOW_S,
        ),
        AlertEvent.DAILY_SUMMARY: AlertRule(
            event=AlertEvent.DAILY_SUMMARY,
            channels=message_channels_for(AlertEvent.DAILY_SUMMARY),
            priority=AlertPriority.LOW,
        ),
    }

    def __init__(self):
        # ``replace`` copies each AlertRule; a shallow dict copy would share the
        # class-level instances and leak ``last_sent`` between instances.
        self._rules: dict[AlertEvent, AlertRule] = {
            k: replace(v) for k, v in self.DEFAULT_RULES.items()
        }
        self._history: list[Notification] = []
        self._max_history = 1000
        self._telegram_config: dict = {}  # bot_token, chat_id
        self._bus_unsubscribes: list = []
        self._enabled = True
        # Which whole multiples of pl_threshold_amount have already been sent.
        self._pnl_steps_reached: set[int] = set()
        self._pnl_step: float = 0.0
        self._summary_day: Optional[tuple[float, str]] = None
        self._consensus_sides: dict[str, SignalDirection] = {}
        self._admit_lock = threading.Lock()
        self._deliveries: queue.Queue = queue.Queue()
        self._deliverer: Optional[threading.Thread] = None

        # Channel handlers
        self._handlers: dict[AlertChannel, callable] = {
            AlertChannel.IN_APP: self._send_in_app,
            AlertChannel.TELEGRAM: self._send_telegram,
            AlertChannel.SMS: self._send_sms,
            AlertChannel.SOUND: self._send_sound,
        }

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, val: bool):
        self._enabled = val

    @property
    def history(self) -> list[Notification]:
        return list(self._history)

    @property
    def unacknowledged_count(self) -> int:
        return sum(1 for n in self._history if not n.acknowledged)

    def configure_telegram(self, bot_token: str, chat_id: str):
        """Set Telegram bot credentials."""
        self._telegram_config = {"bot_token": bot_token, "chat_id": chat_id}
        logger.info(
            "Telegram notifications configured (chat_id=%s)", chat_id[:6] + "..."
        )

    def configure_sms(self, phone: str):
        """Write the SMS destination into ``sms_engine``, which owns it.

        The Notifications and Alerts tab calls this, and the provider stays with
        ``Settings > SMS``. The number this sets and the number that page stores
        are one field, so a number typed on either page reaches ``_send_sms``.
        """
        from ..core.sms_engine import get_sms_engine

        get_sms_engine().set_phone_number(phone)

    def _sms_destination(self) -> str:
        """The number ``sms_engine`` holds, or '' when no page has set one."""
        try:
            from ..core.sms_engine import get_sms_engine

            return str(get_sms_engine()._config.phone_number or "")
        except Exception as exc:
            logger.debug("SMS destination unreadable: %s", exc)
            return ""

    def attach_to_bus(self, bus) -> None:
        """Subscribe ``FILL_TOPIC`` and ``BOT_STATE_TOPICS``, first dropping the earlier ``_bus_unsubscribes``."""
        for unsubscribe in self._bus_unsubscribes:
            try:
                unsubscribe()
            except Exception as exc:
                logger.warning("bus subscription not removed: %s", exc)
        self._bus_unsubscribes = [bus.subscribe(FILL_TOPIC, self._on_trade_filled)]
        for topic in BOT_STATE_TOPICS:
            self._bus_unsubscribes.append(bus.subscribe(topic, self._on_bot_state))
        logger.info(
            "NotificationManager subscribed to %s and %s",
            FILL_TOPIC,
            ", ".join(BOT_STATE_TOPICS),
        )

    def _on_trade_filled(self, event) -> None:
        """Raise ``BUY_FILLED`` or ``SELL_FILLED`` for one ``FILL_TOPIC`` event, read
        through ``read_settled_fill``.
        """
        try:
            fill = read_settled_fill(getattr(event, "data", None))
        except FillShapeError as exc:
            logger.warning("fill announcement raises no alert: %s", exc)
            return
        alert = fill_alert_event(fill.side)
        if alert is None:
            logger.debug("fill with side %r raises no alert", fill.side)
            return
        self.send(alert, FILL_TITLES[alert], fill_message(fill))

    def _on_bot_state(self, event) -> None:
        """Raise the ``BOT_STATE_TOPICS`` alert one topic names; of a run of failed ticks, only the first."""
        alert = BOT_STATE_TOPICS.get(str(getattr(event, "topic", "")))
        data = getattr(event, "data", None) or {}
        if alert is None:
            return
        if alert is AlertEvent.BOT_ERROR and data.get("consecutive") != 1:
            return
        config = data.get("config")
        market = str(getattr(config, "symbol", "") or data.get("bot_id", ""))
        if alert is AlertEvent.BOT_ERROR:
            words = str(data.get("error", ""))
        else:
            venue = str(getattr(config, "exchange_id", "") or "").capitalize()
            words = BOT_STATE_WORDS[alert].format(venue=venue)
        self.send(alert, BOT_STATE_TITLE_FORMATS[alert].format(market=market), words)

    def set_rule(
        self,
        event: AlertEvent,
        enabled: bool = None,
        channels: list[AlertChannel] = None,
        priority: AlertPriority = None,
    ):
        """Update an alert rule."""
        if event not in self._rules:
            return
        rule = self._rules[event]
        if enabled is not None:
            rule.enabled = enabled
        if channels is not None:
            rule.channels = channels
        if priority is not None:
            rule.priority = priority

    def set_route(self, event_name: str, channel_name: str, routed: bool) -> bool:
        """Route one event to one channel, or stop routing it, and report the change.

        The two names are the ones ``get_config`` reports, so the Event Routing
        table writes back in the vocabulary it read, and the write lands in
        ``set_rule``.
        """
        try:
            event = AlertEvent(str(event_name))
            channel = AlertChannel[str(channel_name)]
        except (ValueError, KeyError):
            logger.warning(
                "no route for event %r on channel %r", event_name, channel_name
            )
            return False
        rule = self._rules.get(event)
        if rule is None:
            return False
        taken = [one for one in rule.channels if one is not channel]
        if routed:
            taken.append(channel)
        if taken == rule.channels:
            return False
        self.set_rule(event, channels=taken)
        return True

    def send(
        self, event: AlertEvent, title: str, message: str, force: bool = False
    ) -> Optional[Notification]:
        """Queue one alert its rule admits for ``ALERT_THREAD``; None when suppressed."""
        with self._admit_lock:
            if not self._enabled and not force:
                return None

            rule = self._rules.get(event)
            if not rule or not rule.enabled:
                return None

            now = time.time()
            if now - rule.last_sent < rule.cooldown_seconds:
                return None

            rule.last_sent = now
            channels = list(rule.channels)
            notification = Notification(
                timestamp=now,
                event=event,
                priority=rule.priority,
                title=title,
                message=message,
                channels_sent=[one.name for one in channels],
            )
            self._history.append(notification)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history :]
            self._deliveries.put((notification, channels))
            if self._deliverer is None or not self._deliverer.is_alive():
                self._deliverer = threading.Thread(
                    target=self._deliver_queued, daemon=True, name=ALERT_THREAD
                )
                self._deliverer.start()

        return notification

    def drain(self) -> None:
        """Wait until ``ALERT_THREAD`` has run every queued alert; ``main`` calls it at shutdown."""
        self._deliveries.join()

    def _deliver_queued(self) -> None:
        """Run each ``_deliveries`` entry's channels, oldest first, for the life of the process."""
        while True:
            notification, channels = self._deliveries.get()
            try:
                self._deliver(notification, channels)
            except Exception as exc:
                logger.error("alert %s not delivered: %s", notification.event, exc)
            finally:
                self._deliveries.task_done()

    def _deliver(self, notification: Notification, channels: list) -> None:
        """Hand ``notification`` to the handler of each of ``channels``, logging a handler's fault."""
        for channel in channels:
            handler = self._handlers.get(channel)
            if handler:
                try:
                    handler(
                        notification.event,
                        notification.title,
                        notification.message,
                        notification.priority,
                    )
                except Exception as e:
                    logger.error("Notification channel %s failed: %s", channel.name, e)

    def send_risk_alerts(self, alerts: list) -> None:
        """Send each ``RiskAlert`` in ``alerts`` as ``risk_alert_event`` names it, titled with its rule."""
        for alert in alerts:
            self.send(
                risk_alert_event(alert),
                RISK_TITLE_FORMAT.format(rule=alert.rule_name),
                alert.message,
            )

    def check_pnl_milestone(self, total_pnl: float):
        """Raise ``PNL_MILESTONE`` for each new multiple of the stored threshold.

        ``Settings > SMS`` stores that figure as ``pl_threshold_amount``, so the
        milestones are the operator's own figure. A changed figure clears the
        multiples already reached.
        """
        step = self._pnl_threshold()
        if step <= 0:
            return
        if step != self._pnl_step:
            self._pnl_step = step
            self._pnl_steps_reached.clear()
        reached = int(total_pnl // step)
        if reached < 1 or reached in self._pnl_steps_reached:
            return
        self._pnl_steps_reached.add(reached)
        self.send(
            AlertEvent.PNL_MILESTONE,
            f"P/L Milestone: ${reached * step:,.2f}",
            f"Portfolio has reached ${total_pnl:,.2f} in realized P/L.",
        )

    def _pnl_threshold(self) -> float:
        """The ``pl_threshold_amount`` ``sms_engine`` holds, or 0.0 when unreadable."""
        try:
            from ..core.sms_engine import get_sms_engine

            return float(get_sms_engine()._config.pl_threshold_amount)
        except Exception as exc:
            logger.debug("P/L threshold unreadable: %s", exc)
            return 0.0

    def check_daily_summary(self, day_start_s: float, words: str) -> None:
        """Hold ``words`` for the day ``day_start_s`` opens, never an earlier day, and send the held day when a later opens."""
        held = self._summary_day
        if held is not None and day_start_s < held[0]:
            return
        self._summary_day = (day_start_s, words)
        if held is None or day_start_s == held[0]:
            return
        day = time.strftime(DAY_FORMAT, time.localtime(held[0]))
        self.send(
            AlertEvent.DAILY_SUMMARY,
            DAILY_SUMMARY_TITLE_FORMAT.format(day=day),
            held[1],
        )

    def note_consensus(
        self, bot_id: str, market: str, landed: SignalDirection, confidence: float
    ) -> None:
        """Raise ``TA_CONSENSUS_FLIP`` where ``landed`` turns ``bot_id``'s vote to the side it did not hold."""
        held = self._consensus_sides.get(bot_id)
        side, turned = consensus_turn(held, landed)
        if side is not None:
            self._consensus_sides[bot_id] = side
        if turned and held is not None:
            self.send(
                AlertEvent.TA_CONSENSUS_FLIP,
                CONSENSUS_FLIP_TITLE_FORMAT.format(market=market),
                CONSENSUS_FLIP_WORDS_FORMAT.format(
                    held=held.name, landed=landed.name, confidence=confidence
                ),
            )

    def acknowledge_all(self):
        """Mark all notifications as acknowledged."""
        for n in self._history:
            n.acknowledged = True

    def get_config(self) -> dict:
        """Return current notification configuration."""
        return {
            "enabled": self._enabled,
            "telegram_configured": bool(self._telegram_config.get("bot_token")),
            "sms_configured": bool(self._sms_destination()),
            "rules": {
                event.value: {
                    "enabled": rule.enabled,
                    "channels": [c.name for c in rule.channels],
                    "priority": rule.priority.value,
                    "cooldown": rule.cooldown_seconds,
                }
                for event, rule in self._rules.items()
            },
        }

    def _send_in_app(
        self, event: AlertEvent, title: str, message: str, priority: AlertPriority
    ):
        """In-app notification (logged, picked up by GUI), named with its event."""
        logger.info(
            "NOTIFICATION [%s] %s: %s — %s", priority.value, event.value, title, message
        )

    def _send_telegram(
        self, event: AlertEvent, title: str, message: str, priority: AlertPriority
    ):
        """Send via Telegram Bot API."""
        token = self._telegram_config.get("bot_token")
        chat_id = self._telegram_config.get("chat_id")
        if not token or not chat_id:
            logger.debug("Telegram not configured, skipping")
            return

        icon = {"low": "ℹ️", "medium": "📊", "high": "⚠️", "critical": "🚨"}.get(
            priority.value, "📌"
        )
        text = f"{icon} *{title}*\n{message}"

        try:
            import urllib.request
            import json

            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = json.dumps(
                {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
            ).encode()
            req = urllib.request.Request(
                url, data=data, headers={"Content-Type": "application/json"}
            )
            safe_urlopen(req, timeout=10)
            logger.debug("Telegram sent %s: %s", event.value, title)
        except Exception as e:
            logger.warning("Telegram send failed: %s", e)

    def _send_sms(
        self, event: AlertEvent, title: str, message: str, priority: AlertPriority
    ):
        """Send one message through ``sms_engine``, naming which event fired.

        ``EVENT_MESSAGE_KIND`` names the engine's event kind, which is the
        switch the operator ticks on ``Settings > SMS``. The engine holds the
        destination and the rate caps, so nothing here keeps a second copy.
        """
        kind = message_kind(event)
        if kind is None:
            logger.debug("%s reaches no message switch; not sent", event.value)
            return
        try:
            from ..core.sms_engine import get_sms_engine

            get_sms_engine().send(f"{title}: {message}", kind)
        except Exception as e:
            logger.warning("SMS send failed: %s", e)

    def _send_sound(
        self, event: AlertEvent, title: str, message: str, priority: AlertPriority
    ):
        """Play alert sound."""
        try:
            from ..core.sound_engine import get_sound_engine

            se = get_sound_engine()
            if priority == AlertPriority.CRITICAL:
                se.play_error()
            elif priority == AlertPriority.HIGH:
                se.play_state_change()
            else:
                se.play_state_change()
        except Exception as _sf_exc:  # noqa: BLE001
            logger.debug("alert sound playback failed: %s", _sf_exc)


# Singleton
_instance: Optional[NotificationManager] = None


def get_notification_manager() -> NotificationManager:
    """The process-wide ``NotificationManager``, already subscribed to ``FILL_TOPIC``.

    ``attach_to_bus`` runs here, so no manager exists without the subscription
    that turns a fill into a message.
    """
    from .sim_run import current_run

    run = current_run()
    if run is not None:
        return run.notification_manager
    global _instance
    if _instance is None:
        _instance = NotificationManager()
        from .event_bus import get_event_bus

        _instance.attach_to_bus(get_event_bus())
    return _instance


def send_api_error(venue: str, words: str) -> None:
    """Send ``API_ERROR`` naming ``venue`` and, in ``words``, the call it refused."""
    _send_quietly(
        AlertEvent.API_ERROR,
        API_ERROR_TITLE_FORMAT.format(venue=str(venue).capitalize()),
        words,
    )


def send_low_balance(market: str, words: str) -> None:
    """Send ``LOW_BALANCE`` naming ``market`` and, in ``words``, the cash a buy found short."""
    _send_quietly(
        AlertEvent.LOW_BALANCE, LOW_BALANCE_TITLE_FORMAT.format(market=market), words
    )


def send_spread_detected(subject: str, words: str) -> None:
    """Send ``SPREAD_DETECTED`` naming ``subject`` and, in ``words``, the spread found."""
    _send_quietly(
        AlertEvent.SPREAD_DETECTED, SPREAD_TITLE_FORMAT.format(subject=subject), words
    )


def note_consensus_vote(bot_id: str, market: str, summary: Any) -> None:
    """Hand one ``VotingSummary`` to ``NotificationManager.note_consensus``, and log any fault it raises."""
    try:
        get_notification_manager().note_consensus(
            bot_id, market, summary.consensus_direction, summary.consensus_confidence
        )
    except Exception as exc:
        logger.warning("vote of bot %s not read for a flip: %s", bot_id, exc)


def _send_quietly(event: AlertEvent, title: str, message: str) -> None:
    """Hand one alert to ``get_notification_manager``, and log any fault it raises."""
    try:
        get_notification_manager().send(event, title, message)
    except Exception as exc:
        logger.warning("alert %s not sent: %s", event.value, exc)
