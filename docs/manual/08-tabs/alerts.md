# Notifications and Alerts

Reference. Two channel forms and a Save button on the left. The Event Routing
table and the Notification History table on the right.

## What the Event Routing table is for

The table is the map from an event to the channels that carry it. One row per
event. One column per channel. A cell reads `Yes` when the event reaches that
channel and `No` when it does not.

The operator clicks a routing cell to change it. The click writes the channel
list the notification manager reads, so the next alert of that event follows
the new reading.

```mermaid
flowchart LR
    A[click a routing cell] --> B[alerts_tab_surface, in toggle_route]
    B --> C[notifications, in set_route]
    C --> D[notifications, in set_rule]
    D --> E[AlertRule.channels]
    F[a filled trade] --> G[notifications, in send]
    E --> G
    G --> H[the channel handler]
```

Both builds enter one method (`src/gui/alerts_tab.py, in AlertsTab._toggle_route`).
The Qt table reaches it from a cell click, and the drawn page from the route its
request carries (`src/gui/react_alerts_tab.py, in AlertsReactTab._apply_request`).

One function holds the flip itself, so one gesture writes one rule
(`src/gui/main_tabs/alerts_tab_surface.py, in toggle_route`).

## The columns come from one declaration

One declaration names one channel per column, with the heading above it
(`src/gui/main_tabs/alerts_tab_surface.py, in ROUTING_COLUMNS`). The rules
table's columns, their count and the routed channels are all read from it.

| Column | Channel | What carries the message |
| ------ | ------- | ------------------------ |
| Event | — | the event name, titled |
| Priority | — | the rule's priority word |
| In-App | `IN_APP` | the log spool the window reads |
| Telegram | `TELEGRAM` | the Telegram Bot API |
| SMS | `SMS` | `src/core/sms_engine.py, in SMSEngine.send` |
| Sound | `SOUND` | the alert sound engine |

The Qt table takes its count and its headings from those names. The drawn page
takes the same headings from the payload
(`src/gui/main_tabs/alerts_tab_surface.py, in build_view_model`). Removing one
entry from the declaration removes that column from both builds together, so
the two cannot disagree on a channel.

## Which events reach the message channels

One table pairs an event with the SMS switch that gates it
(`src/core/notifications.py, in EVENT_MESSAGE_KIND`). An event listed there also
reaches Telegram and SMS (`src/core/notifications.py, in message_channels_for`).
An event left out reaches the in-app spool and the sound engine alone.

Eleven of the fourteen events are paired. `Buy filled` and `Sell filled` are
among them, so a filled trade reaches in-app, Telegram and SMS.

The switch on `Settings > SMS` gates the send as well. The SMS engine refuses,
and writes the refusal to the log, when the group is off, when no switch names
the event kind, or when the rate caps are reached
(`src/core/sms_engine.py, in SMSEngine.send`). A ticked SMS cell routes the
event and does not override the switch.

## The dollar figure in a fill message

A fill message prints the kind, the units, the price and the dollars of one fill
(`src/core/notifications.py, in fill_message`). The dollars are the fill's own
dollar field, as the contract reader returns it
(`src/core/emit_contracts.py, in read_settled_fill`).

Every place in the bot that books a fill sends it in one shape. The fill event's
contract requires every field of that shape but the target growth map, the
dollars among them (`src/core/emit_contracts.py, in SettledFill`). A fill that is
not in that shape raises no alert, and the refusal is written to the log.

`src/core/notifications.py, in fill_message`

```python
    usd = _as_number(fill.usd)
```

## The state of this screen

The variant table registers both builds under one name, and nothing asks it for
that class (`src/gui/variant_surface.py, in ALERTS`). The window sets its Alerts
page to nothing, so the running window builds no Alerts page and the dashboard
refresh skips it
(`src/gui/main_tabs/retired_tabs.py, in RetiredTabsMixin._install_retired_tab_sentinels`).

Both builds of the screen are complete, and both draw the same six columns. Both
stay in the source folder, and a packaged build carries neither, as
[17-what-the-build-includes.md](../../reference/17-what-the-build-includes.md)
states.

The engine behind this screen keeps running. The window builds the notification
manager at launch, and each dashboard refresh hands it the fleet's total
realised P/L for the milestone check
(`src/gui/main_window.py, in MainWindow._refresh_dashboard`).
[The header strip](../06-trading-tab.md#the-header-strip) gives the refresh's
cadence.

Run from the source folder, the page's surface loads only when a request for the
page arrives, so a session that never asks for it never imports it. The page's
bridge method is read from the one module that names every retired page's
method. [How a screen reaches its renderer](README.md#how-a-screen-reaches-its-renderer)
states what a packaged build answers.

`src/gui/main_tabs/alerts_tab_surface.py, in METHOD`

```python
METHOD = retired_surfaces.ALERTS_TAB_METHOD
```

Back to [the subsystem index](README.md).
