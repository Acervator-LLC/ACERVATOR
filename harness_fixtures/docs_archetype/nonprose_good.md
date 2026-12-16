# Faults Outside Prose

Explanation. I keep the same faults inside code, a table, a citation and
quoted log text, where none of them reads as prose.

```text
The log printed occassional misses where he was told that its a silly loop.
The bot held the order but it was not filled.
This was not used much because the software failed because it crashed.
```

I quote the inline log `occassional misses where he was told that its a silly loop` here.

| log line | reading |
|---|---|
| The bot held the order but it was not filled. | This was not used much because the software failed because it crashed. |

The rule reads src/exchange/ccxt_connector.py, in sync_connect, and deploy/kiosk/systemd/acervator.service.

The log printed "occassional misses where he was told that its a silly loop, and this was not used much because the software failed because it crashed, but it was not filled by the bot".
