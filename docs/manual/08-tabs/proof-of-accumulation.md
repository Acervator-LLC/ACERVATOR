# Proof of Accumulation (Anonymized Trading Tournaments Via Blockchain)

This feature is currently proposed as a concept but will likely require the building of a supporting blockchain team for proper/full implementation. This system is designed to enable users of Acervator to compete against each other anonymously via our own Proof of Accumulation blockchain. The idea is to convert trades executed into videogame metrics. One such metric is damage to a coliseum-style monster or a fellow trader in a 1v1 face-off. This further positions the platform as a surgical tool. The tool can be finely tuned and customized to produce intense competition scenarios between entire groups of traders. This, of course, opens the door for actual tokenized Trading Guilds. These Trading Guilds may require their members to have a certain number of PoA tokens under their belt to join. There will be much more to follow on this, as I do intend to scaffold it out for internal testing.

Now: no Proof of Accumulation code is in the program. The tab bar draws a PoA tab and a Quint tab, and neither tab opens.

Code: `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`; `src/gui/main_window.py, in MainWindow._add_inactive_tabs`

This reference page tells you more about the design. It also tells you what the PoA and Quint tabs do today.

Code: `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`

## The design

In the design, each user's bots certify their trades on the Proof of Accumulation blockchain. Every competitor can see the certified results. No competitor can see who the user is, or how the user tuned the bots. The winners of a tournament take a token on Base, a blockchain network that Coinbase built. The program holds none of the design yet.

Code: `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`

## The PoA and Quint tabs

The tab bar draws the PoA and Quint tabs side by side, between Swarm and History. A click, a key or a drag opens neither one, in both builds of the window. If a drag puts another tab between them, the window moves Quint back beside PoA. [The tab bar](../08-tabs.md#the-tab-bar) tells how the bar works.

Code: `src/gui/main_tabs/main_window_surface.py, in CANONICAL_TAB_ORDER`; `src/gui/main_window.py, in MainWindow._add_inactive_tabs`; `src/gui/react_main_window.py, in MainTabBookReact.run_action`; `src/gui/main_window.py, in MainWindow._join_inactive_tabs`

One list in the code names the two tabs, in the order the bar draws them.

Code: `src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`

```python
POA_TAB = "PoA"
QUINT_TAB = "Quint"

#: The tabs the bar draws and no click, key or drag opens, side by side in this order.
INACTIVE_TABS = (POA_TAB, QUINT_TAB)
```

Rest the pointer on either tab to read its description. The PoA tab's description names Proof of Accumulation, and says the tab is not open yet. The Quint tab's description names the Quintessence Wallet, and says the same.

Code: `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`; `src/gui/main_window.py, in MainWindow._describe_main_tabs`

## Quintessence

In the design, Quintessence is the currency of Proof of Accumulation. A user earns Quintessence each time one of the user's bots certifies a trade. Proof of Accumulation charges every fee in Quintessence. The Quint tab is for the wallet that holds it.

Code: `src/gui/main_tabs/main_window_surface.py, in TAB_TOOLTIPS`

The header strip above the tab bar has a QUINT column. QUINT draws in grey, and it reads no balance. It stays that way until the Quint chain and its token are live. [The money strip](portfolio-panels.md#the-money-strip) describes the strip.

Code: `src/gui/main_tabs/header_strip_surface.py, in QUINT_TOOLTIP`; `src/gui/main_tabs/header_strip_surface.py, in VALUE_SKIN_INACTIVE`
