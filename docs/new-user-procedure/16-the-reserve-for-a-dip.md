# Step 16 — The reserve for a dip

One step of the [New User Procedure](README.md) how-to.

![Hedge Rebalance Active opens ticked. Press Next.](figures/step-16-the-reserve-for-a-dip.png)

**Hedge Rebalance Active decides whether the dip reserve limits the bot.**

Hedge Rebalance is a group further down the same page, below Advanced Scrumming.
It holds money the bot keeps apart from Target Balance.

The tick decides whether that money sets a limit. The manual says it
determines whether price drifting below the first entry price can draw on a
limited amount of funds at bearish thresholds. Put plainly: with the box ticked,
every buy the bot makes below its average entry price comes out of this reserve,
and once the reserve is empty the bot makes no buy of its own.

Hedge Balance is the size of the reserve. A fresh install opens it at $ 200.00.
The manual calls it the limit on the extra money one bot is allowed to absorb
when price drifts below its first entry price. A hedge buy spends up to half of
what the reserve holds at that moment, and a fold below the entry price spends at
most what is left.

A reserve of zero is not an off switch. With the box ticked, zero is an empty
reserve that never refills, so the bot makes no buy of its own. Clearing the
tick is what turns the hedge off.

With the box clear, the reserve is frozen, and only the cash the exchange reports
free limits a buy below the entry price. With the box ticked, the ceiling is the
Hedge Balance figure, and every sale the bot makes puts its dollars back into the
reserve, up to that ceiling.

This is money beyond Target Balance. With the box ticked, it is the most the bot
spends below its entry price before it waits for a sale. With the box clear, a
long fall keeps the bot buying while the wallet holds cash, which pays well if
the fall ends and costs more if it does not.

The live fleet runs it off on 32 of its 38 bots and on for 6. The box opens
ticked, so a reader starting now sees it ticked and the fleet mostly runs it
clear. Thirty-six of the 38 hold a reserve of zero; the other two hold the figure
a fresh install ships. Starting with the box ticked keeps a first bot inside two
numbers the reader chose, Target Balance and Hedge Balance, which are the easier
things to judge after a week of trading.

Next leaves Trading Parameters and opens Phantom Bots.
