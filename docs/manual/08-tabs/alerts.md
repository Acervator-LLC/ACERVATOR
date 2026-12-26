# Notifications and Alerts

This reference page tells you how the platform sends an alert, and what the Notifications and Alerts screen shows. An alert is a short message that the program sends when an event happens, such as a filled trade or a lost exchange connection.

Code: `src/core/notifications.py, in AlertEvent`; `src/core/notifications.py, in NotificationManager.send`

The notification manager is the part of the program that sends every alert. It runs from the launch, with or without the screen. The running window does not build the screen. [The state of this screen](#the-state-of-this-screen) tells you why, and what still runs.

Code: `src/core/notifications.py, in get_notification_manager`; `src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`

The screen has two halves. The left half holds a status line, an unread count, the Telegram Bot form, the SMS Alerts form and the Save Configuration button. The right half holds the Event Routing table and the Notification History table.

Code: `src/gui/alerts_tab.py, in AlertsTab._setup_ui`; `src/gui/main_tabs/alerts_tab_surface.py, in WIDGETS`

## The two forms

The Telegram Bot form takes a bot token and a chat ID. The SMS Alerts form takes a phone number.

Code: `src/gui/main_tabs/alerts_tab_surface.py, in WIDGETS`

Save Configuration hands the bot token and the chat ID to the notification manager when you fill in both. It hands over the phone number when you fill it in. The values last until the program closes, because nothing writes them to disk.

Code: `src/gui/alerts_tab.py, in AlertsTab._save_config`; `src/core/notifications.py, in NotificationManager.configure_telegram`

The SMS engine is the part of the program that sends text messages. The phone number replaces the number that the SMS engine holds. The next save on Settings > SMS puts back the number that page stores.

Code: `src/core/notifications.py, in NotificationManager.configure_sms`; `src/core/sms_engine.py, in SMSEngine.set_phone_number`; `src/gui/main_window.py, in MainWindow._on_settings_changed`

With both Telegram fields filled, Test Telegram hands over the two values and then reports Failed under the form. The button gives the sending code one value too few, so no test message leaves.

Code: `src/gui/alerts_tab.py, in AlertsTab._test_telegram`; `src/core/notifications.py, in NotificationManager._send_telegram`

Each time the screen redraws, the status line reads Notifications: Active. It adds TG: Connected once the notification manager holds a bot token, and SMS: Connected once the SMS engine holds a phone number.

Code: `src/gui/alerts_tab.py, in AlertsTab.refresh`; `src/core/notifications.py, in NotificationManager.get_config`

## What the Event Routing table is for

The Event Routing table has one row for each of the 16 events that can raise an alert. It has one column for each of the four channels that carry an alert. A cell reads Yes when the event goes to that channel, and No when it does not.

Code: `src/core/notifications.py, in AlertEvent`; `src/gui/main_tabs/alerts_tab_surface.py, in routed_text`

Click a channel cell to turn it from Yes to No, or from No to Yes. The click changes the list of channels that the notification manager keeps for that event. So the next alert of that event goes to the new list. A click in the Event or Priority column changes nothing.

Code: `src/gui/main_tabs/alerts_tab_surface.py, in toggle_route`; `src/gui/main_tabs/alerts_tab_surface.py, in routed_channel`; `src/core/notifications.py, in NotificationManager.set_route`; `src/core/notifications.py, in NotificationManager.set_rule`

A change lasts until the program closes. Nothing writes the lists to disk, so each launch starts from the default lists.

Code: `src/core/notifications.py, in NotificationManager.__init__`; `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`

```mermaid
flowchart LR
    A[A click on a channel cell] --> B[The event's list of channels changes]
    C[An event happens, such as a filled trade] --> D[The notification manager reads the event's list]
    B --> D
    D --> E[Each channel on the list sends the alert]
```

Code: `src/gui/main_tabs/alerts_tab_surface.py, in toggle_route`; `src/core/notifications.py, in AlertRule`; `src/core/notifications.py, in NotificationManager.send`

Both builds of the screen hand a click to the same code, so a click does the same on either build. The Qt table calls it when you click a cell. The React page calls it when its request names a row and a column.

Code: `src/gui/alerts_tab.py, in AlertsTab._toggle_route`; `src/gui/react_alerts_tab.py, in AlertsReactTab._apply_request`

## The table's columns

The table has six columns: Event, Priority, and one column for each channel. One list in the code names the four channel columns and their headings. Both builds take their columns from that list, so the two builds always show the same channels.

Code: `src/gui/main_tabs/alerts_tab_surface.py, in ROUTING_COLUMNS`; `src/gui/main_tabs/alerts_tab_surface.py, in RULES_COLUMNS`; `src/gui/main_tabs/alerts_tab_surface.py, in build_view_model`

| Column | What it shows, or how the channel carries an alert | Code |
| --- | --- | --- |
| Event | The event's name, with a capital at the start of each word, such as Buy Filled | `src/gui/main_tabs/alerts_tab_surface.py, in event_title` |
| Priority | The event's priority: low, medium, high or critical | `src/core/notifications.py, in AlertPriority` |
| In-App | One line in the program log, which the Console tab shows | `src/core/notifications.py, in NotificationManager._send_in_app`; `src/gui/main_tabs/console_tab_surface.py, in HANDLER_LOGGERS` |
| Telegram | A message through the Telegram Bot API, to the chat that the Telegram Bot form names | `src/core/notifications.py, in NotificationManager._send_telegram` |
| SMS | A text message through the SMS engine, by Twilio or by an email-to-text gateway, as Settings > SMS sets it | `src/core/notifications.py, in NotificationManager._send_sms`; `src/core/sms_engine.py, in SMSEngine.send` |
| Sound | The alert tone for a critical alert, and the click for any other alert | `src/core/notifications.py, in NotificationManager._send_sound`; `src/core/sound_engine.py, in SoundEngine.play` |

The Errors and Bot state changes boxes on Settings > Sound switch the alert tone and the click. Enable sound notifications switches every sound.

Code: `src/core/sound_engine.py, in SoundEngine.play`

The Telegram channel sends only after the Telegram Bot form sets a bot token and a chat ID. Nothing else in the program sets them. So while the window builds no Alerts screen, the Telegram channel sends nothing. Each time, it writes one line in the log that says Telegram is not configured.

Code: `src/core/notifications.py, in NotificationManager.configure_telegram`; `src/core/notifications.py, in NotificationManager._send_telegram`

## Which events reach the message channels

Telegram and SMS are the two message channels. One list in the code pairs each of the 16 events with a box on Settings > SMS. So each event goes to In-App, Telegram and SMS, and to any channel its own default adds.

Code: `src/core/notifications.py, in EVENT_MESSAGE_KIND`; `src/core/notifications.py, in message_channels_for`

The table lists the events in the order the screen shows them. It gives each event's priority, its channels at launch, its wait between two alerts, and what raises it in the running program. The screen spells P/L as Pnl, TA as Ta and API as Api in these names.

Code: `src/core/notifications.py, in NotificationManager.DEFAULT_RULES`; `src/gui/main_tabs/alerts_tab_surface.py, in event_title`

| Event | Priority | Channels at launch | Wait between two alerts | What raises it | Code |
| --- | --- | --- | --- | --- | --- |
| Bot Started | low | In-App, Telegram, SMS | 60 seconds | A bot's Start, as its trading loop begins | `src/trading/bot_container.py, in BotContainer.start`; `src/core/notifications.py, in NotificationManager._on_bot_state` |
| Bot Stopped | medium | In-App, Telegram, SMS | 60 seconds | A bot's Stop or Restart, and each running bot at the program's close | `src/trading/bot_container.py, in BotContainer.stop`; `src/core/notifications.py, in NotificationManager._on_bot_state` |
| Bot Error | high | In-App, Sound, Telegram, SMS | 60 seconds | The first failed tick of a run of failed ticks | `src/trading/bot_container.py, in BotContainer._run_with_guard`; `src/core/notifications.py, in NotificationManager._on_bot_state` |
| Bot Paused By Risk | critical | In-App, Sound, Telegram, SMS | none | A hard circuit breaker trip, which pauses the bot. No risk rule pauses a bot. | `src/trading/scrumming/circuit_breakers.py, in CircuitBreakerMixin._send_hold_alert` |
| Buy Filled | low | In-App, Telegram, SMS | 10 seconds | Each buy fill that a bot books | `src/core/notifications.py, in NotificationManager._on_trade_filled`; `src/core/notifications.py, in FILL_COOLDOWN_S` |
| Sell Filled | low | In-App, Telegram, SMS | 10 seconds | Each sell fill that a bot books | `src/core/notifications.py, in NotificationManager._on_trade_filled`; `src/core/notifications.py, in FILL_COOLDOWN_S` |
| Pnl Milestone | medium | In-App, Telegram, SMS | 1 hour | The fleet's realised profit passes a new multiple of the P/L threshold on Settings > SMS | `src/core/notifications.py, in NotificationManager.check_pnl_milestone` |
| Drawdown Warning | high | In-App, Sound, Telegram, SMS | none | The start of a breach of a drawdown risk rule, `max_drawdown` or `critical_drawdown`, at a dashboard refresh | `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in risk_alert_event`; `src/trading/risk_manager.py, in DRAWDOWN_RULES` |
| Risk Warning | high | In-App, Telegram, SMS | none | The start of a breach of any other risk rule, at a dashboard refresh. Its title names the rule. | `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in risk_alert_event`; `src/trading/risk_manager.py, in RiskManager.evaluate` |
| Ta Consensus Flip | medium | In-App, Telegram, SMS | 5 minutes | A Scrumming bot's vote that turns from bullish to bearish, or from bearish to bullish, at its tick | `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/core/notifications.py, in NotificationManager.note_consensus` |
| Spread Detected | low | In-App, Telegram, SMS | 2 minutes | A Market Inspector Refresh that keeps an opposing pair, and a venue book spread past its asset class tolerance | `src/trading/market_inspector.py, in MarketInspector.scan_universe`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread` |
| Connection Lost | high | In-App, Sound, Telegram, SMS | 60 seconds | An exchange call goes unanswered, once until the exchange answers again | `src/exchange/ccxt_connector.py, in note_venue_refusal` |
| Connection Restored | medium | In-App, Telegram, SMS | 60 seconds | The exchange answers again after a lost connection | `src/exchange/ccxt_connector.py, in note_venue_answered` |
| Api Error | high | In-App, Telegram, SMS | 1 hour | An exchange call the venue refuses with an answer, such as a rate limit or a rejected key. On a broker or on Robinhood, also a call that gets no answer. | `src/exchange/ccxt_connector.py, in note_venue_refusal`; `src/exchange/api_logger.py, in note_failed_call` |
| Low Balance | high | In-App, Telegram, SMS | 1 hour | A buy, a first buy or a Manual Fire fold that the free cash cannot cover | `src/core/notifications.py, in send_low_balance`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash` |
| Daily Summary | low | In-App, Telegram, SMS | 60 seconds | The first dashboard refresh of a new day, once a day | `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in NotificationManager.check_daily_summary` |

An alert raised during its wait goes to no channel, not even In-App. The Notification History table does not list it.

Code: `src/core/notifications.py, in NotificationManager.send`

Each paired event names one box on Settings > SMS. The table gives each box and the events it switches.

Code: `src/core/notifications.py, in EVENT_MESSAGE_KIND`; `src/core/sms_engine.py, in EVENT_SWITCHES`

| Box on Settings > SMS | Events it switches | Code |
| --- | --- | --- |
| Buy fills | Buy Filled | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Sell fills | Sell Filled | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Bot state changes (start/stop/error) | Bot Started, Bot Stopped, Bot Error, Bot Paused By Risk | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| API errors and failures | Api Error | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| P/L threshold alerts | Pnl Milestone, Drawdown Warning | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Low balance warnings | Low Balance | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Exchange connection status | Connection Lost, Connection Restored | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Daily summary | Daily Summary | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| TA consensus flips | Ta Consensus Flip | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Spread detected | Spread Detected | `src/core/sms_engine.py, in EVENT_SWITCHES` |
| Risk warnings | Risk Warning | `src/core/sms_engine.py, in EVENT_SWITCHES` |

A text message goes only while Enable SMS notifications and the event's own box are both ticked. With Delivery on Immediate, the engine also drops a message past Max messages per hour, or inside Min time between messages. A Yes in the SMS column sends the event to the SMS engine, and the boxes still decide.

Code: `src/core/sms_engine.py, in SMSEngine.send`

With Delivery on a batch length, the engine holds each message and sends one batch at the end of each interval of that length. [The Settings page](settings.md) gives the batch rules.

Code: `src/core/sms_engine.py, in SMSEngine.send`; `src/core/sms_engine.py, in SMSEngine._send_queue`

The SMS channel writes a line in the log when it sends nothing for one of three reasons. Enable SMS notifications is off, no box names the event, or the event's box is off. It writes no line when the engine drops a message for the hourly limit, or for the time between messages.

Code: `src/core/notifications.py, in NotificationManager._send_sms`; `src/core/sms_engine.py, in SMSEngine.send`

The launch hands the saved Settings > SMS values to the SMS engine before the first fill. Save on that page hands them over again at once.

Code: `main.py, in main`; `src/core/sms_engine.py, in sms_config_from_settings`; `src/gui/main_window.py, in MainWindow._on_settings_changed`

## The day's summary, a vote's turn and a spread

The Daily Summary carries the two figures the header strip shows since 00:00: CYCLES TODAY, and TRADES / FILLS PER DAY. Each figure reads as the header writes it.

Code: `src/gui/main_tabs/header_strip_surface.py, in day_summary`; `src/gui/main_tabs/header_strip_surface.py, in DAY_CARD_KEYS`

The notification manager holds the day's figures from each dashboard refresh. At the first refresh of the next day, it sends them, with that day's date in the title. It never goes back to an earlier day, so a clock set back sends nothing. A new launch starts with no day held, so a restart inside a day sends no second message. A day that ends while the program is closed sends nothing.

Code: `src/core/notifications.py, in NotificationManager.check_daily_summary`

The TA Consensus Flip reads each Scrumming bot's vote at its tick. A flip is a vote that lands on bullish after the bot last held bearish, or on bearish after it last held bullish. A neutral vote keeps the side the bot held. So bullish, neutral, bearish is one flip, at bearish. The first side a bot reads after a launch is no flip.

Code: `src/trading/scrumming_bot.py, in ScrummingBot.tick`; `src/core/notifications.py, in consensus_turn`

The message names the bot's market, the two sides and the vote's confidence, such as `BULLISH to BEARISH at confidence 0.38`.

Code: `src/core/notifications.py, in CONSENSUS_FLIP_WORDS_FORMAT`

Spread Detected comes from two readings. A Market Inspector Refresh that keeps opposing pairs sends one notice that names each pair. A venue book spread past its asset class tolerance sends one notice that names the market, the spread and the tolerance. That reading holds a sale, a fold buy or a Manual Fire, and an exit sells all the same.

Code: `src/trading/market_inspector.py, in MarketInspector.scan_universe`; `src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`

## The dollar figure in a fill message

A fill is one trade that the exchange completed. Each fill alert has a title, Buy filled or Sell filled, and a message. The message gives the trade's kind, its units, its price and its dollar value, in that order.

Code: `src/core/notifications.py, in FILL_TITLES`; `src/core/notifications.py, in fill_message`

The kind is the bot's own name for the trade, such as SCRUM or FOLD. The message shows the units to six decimal places, the price to eight, and the dollars to two.

Code: `src/core/emit_contracts.py, in TRADE_TYPES`; `src/core/notifications.py, in fill_message`

So a fold of 1.5 units at $2, worth $3, reads `FOLD: 1.500000 units at $2.00000000, $3.00`.

Code: `src/core/notifications.py, in fill_message`

The dollar value is the fill's own dollar field. The notification manager reads each fill through one checker, which first makes sure the fill has the right fields.

Code: `src/core/emit_contracts.py, in read_settled_fill`; `src/core/emit_contracts.py, in SettledFill`

A bot reports each fill once, always with the same set of fields. Each report must carry every field of that set, the dollar value among them, with two exceptions. The Target growth details come only with a fold that ran the step that grows the Target Balance. Of the two fee fields, exactly one comes: the exchange's fee, or the reason the exchange gave none.

Code: `src/trading/bot_container.py, in BotContainer._announce_fill`; `src/core/emit_contracts.py, in CONTRACTS`

A fill report that breaks this rule raises no alert. The log then gets one line that names each fault.

Code: `src/core/notifications.py, in NotificationManager._on_trade_filled`; `src/core/emit_contracts.py, in FillShapeError`

The notification manager runs the channels of every alert on one background thread, in the order the alerts came. So a slow Telegram message or mail server never holds up a bot or the window.

Code: `src/core/notifications.py, in ALERT_THREAD`; `src/core/notifications.py, in NotificationManager.send`

A Telegram message shows an icon for the priority and the title in bold, with the message on the next line. A text message starts with QAT and the time in square brackets, then the title, a colon and the message.

Code: `src/core/notifications.py, in NotificationManager._send_telegram`; `src/core/notifications.py, in NotificationManager._send_sms`; `src/core/sms_engine.py, in SMSEngine.send`

A batch starts with QAT, the time and the count of notices. Then each notice takes one line: the time it came, its title, a colon and its message.

Code: `src/core/sms_engine.py, in batch_messages`

## The Notification History table

This table lists the newest 100 alerts, newest first. Its columns are Time, Priority, Title, Message and Channels. The Message column shows the first 60 characters.

Code: `src/gui/alerts_tab.py, in AlertsTab.refresh`; `src/gui/main_tabs/alerts_tab_surface.py, in HISTORY_COLUMNS`

The notification manager keeps the newest 1,000 alerts until the program closes.

Code: `src/core/notifications.py, in NotificationManager.__init__`; `src/core/notifications.py, in NotificationManager.history`

The Channels column names each channel on the event's list. A channel counts even when it sent nothing, as Telegram does with no bot token.

Code: `src/core/notifications.py, in NotificationManager.send`

An alert not yet read shows in bright text, and the unread count at the top of the left half counts it. Acknowledge All marks every alert as read.

Code: `src/gui/alerts_tab.py, in AlertsTab.refresh`; `src/core/notifications.py, in NotificationManager.acknowledge_all`

## The state of this screen

The running window does not build this screen. The list of screens holds both builds under the name Notifications and Alerts, and no part of the window asks that list for it.

Code: `src/gui/variant_surface.py, in ALERTS`; `src/gui/variant_surface.py, in surface_class`

When the window builds its tabs, it marks its Alerts page as not built. So the dashboard refresh finds no Alerts page, and skips it.

Code: `src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`; `src/gui/main_window.py, in MainWindow._refresh_dashboard`

Both builds of the screen are complete, and both draw the same six columns. They stay in the source folder. A packaged build leaves out both, and the module that describes the screen too. [What the build includes](../../reference/17-what-the-build-includes.md) states the rule.

Code: `tools/spec_common.py, in retired_src_modules`

The notification manager runs without the screen. The launch builds it before the window opens, and from then on it listens for each fill and each bot's start, stop and failed tick. The window takes the same notification manager.

Code: `main.py, in main`; `src/core/notifications.py, in get_notification_manager`; `src/core/notifications.py, in NotificationManager.attach_to_bus`; `src/gui/main_window.py, in MainWindow.__init__`

At the program's close, the notification manager finishes every alert it holds. Then the SMS engine sends what its batch holds.

Code: `main.py, in main`; `src/core/notifications.py, in NotificationManager.drain`; `src/core/sms_engine.py, in SMSEngine.send_queued`

Each dashboard refresh hands the notification manager three things. One is each risk alert, raised once when a breach starts: a drawdown rule's alert as a Drawdown Warning, and any other rule's alert as a Risk Warning. The second is the fleet's total realised profit, for the milestone check. The third is the header's two figures since 00:00, for the Daily Summary. [The header strip](../06-trading-tab.md#the-header-strip) gives how often the refresh runs.

Code: `src/gui/main_window.py, in MainWindow._refresh_dashboard`; `src/core/notifications.py, in NotificationManager.send_risk_alerts`; `src/core/notifications.py, in NotificationManager.check_pnl_milestone`; `src/core/notifications.py, in NotificationManager.check_daily_summary`

Run from the source folder, the module that describes the screen loads only when a request for the screen arrives. A request comes only through the desktop bridge. The bridge runs only when the desktop shell starts the program with its bridge option. So a session that never asks for the screen never loads that module.

Code: `src/gui/main_tabs/retired_surfaces.py, in on_demand_handlers`; `src/core/desktop_bridge.py, in build_registry`; `main.py, in bridge_requested`; `desktop/main.js, in BRIDGE_FLAG`

The screen's request name comes from the one list that names a request for each screen the window does not build. [How a screen reaches its renderer](README.md#how-a-screen-reaches-its-renderer) states what a packaged build answers.

Code: `src/gui/main_tabs/retired_surfaces.py, in ALERTS_TAB_METHOD`; `src/gui/main_tabs/alerts_tab_surface.py, in METHOD`

Back to [the subsystem index](README.md).
