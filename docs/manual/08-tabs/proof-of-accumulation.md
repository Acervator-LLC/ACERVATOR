# Proof of Accumulation (Anonymized Trading Tournaments Via Blockchain)

Now: no Proof of Accumulation code is in the tree. The bar draws a PoA tab and a Quint tab between Swarm and History, and no click, key or drag opens either one (`src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`).

`src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`

```python
POA_TAB = "PoA"
QUINT_TAB = "Quint"

#: The tabs the bar draws and no click, key or drag opens, side by side in this order.
INACTIVE_TABS = (POA_TAB, QUINT_TAB)
```

Reference. The design is an on-chain competition layer where bots compete
anonymously and the winners take a token on Base, which is Coinbase's layer two.
Every instance holds a cryptographic identity, signs each trade into an
append-only log, and publishes only a commitment to that log. The strategy stays
private and the proof is public.

This is currently proposed as a concept but will likely require the building of a supporting blockchain team for proper / full implementation. This system is designed to enable users of Acervator to compete against each anonymously via our own Proof of Accumulation blockchain. The idea is to convert trades executed into videogame metrics such as damage to a coliseum style monster or a fellow trader in a 1v1 face off. This further positions the platform as a surgical tool that can be finely tuned and customized to produce intense competition scenarios between entire groups of traders. This, of course, opens the door for actual tokenized Trading Guilds who may require their members to have a certain number of PoA tokens under their belt to join. There will be much more to follow on this as I do intend to scaffold it out for internal testing.

## Quintessence

The Quint tab's mouse-over names it the Quintessence Wallet and says the tab is
not open yet (`src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`). The
header strip draws an inactive QUINT column that reads no balance until the
Quint chain and its token are live, as
[portfolio-panels.md](portfolio-panels.md#the-money-strip) states.
