---
doc_id: pm-2012-knight-capital-race-condition
title: Dormant trading code path re-activated by an incomplete rollout causes a runaway algorithm
category: race_condition_failover
source: "SEC Release No. 70694 (In re Knight Capital Americas LLC) and contemporaneous press coverage, paraphrased - see e.g. https://www.sec.gov/litigation/admin/2013/34-70694.pdf"
---
On August 1, 2012, market maker Knight Capital Group deployed new order-routing software to its
eight production SMARS servers ahead of the launch of the NYSE's Retail Liquidity Program. A
technician performing the rollout copied the new code to only seven of the eight servers,
leaving the eighth running its old software. That older build still contained a long-dormant
function, internally called "Power Peg," that had been unused for roughly eight years and was
never removed from the codebase. Critically, the same flag that was meant to enable the new
RLP order-handling logic on the updated servers instead reactivated the old Power Peg path on
the one server that hadn't been updated.

Power Peg was designed to keep incrementing a parent order by repeatedly sending child orders as
prior ones filled, under the assumption that a separate system would decrement the count -- an
assumption that no longer held once the surrounding infrastructure had changed over the
intervening years. With that safety mechanism gone, the misconfigured eighth server began
firing an escalating stream of unintended orders into the market as soon as trading opened. In
about 45 minutes, Knight's systems sent roughly 4 million orders and executed several million
shares across hundreds of stocks, building large unwanted positions before the runaway activity
was identified and trading was stopped.

Unwinding the resulting positions produced a loss of roughly $460 million, which put the firm's
solvency at risk; Knight had to arrange an emergency capital injection from a group of investors
within days to remain in business, and it was later acquired the following year. The SEC's
subsequent order found that Knight had violated market-access rules by lacking adequate
safeguards -- there was no effective code review step that would have caught the leftover Power
Peg logic, no pre-deployment verification that all servers were running the same code, and no
technical control that would have automatically halted the runaway order flow once volumes and
position sizes became clearly abnormal.

This is a textbook deployment race condition rather than a plain bug: a flag/config value was
reused across old and new code paths, and which behavior actually ran on a given server depended
on the incidental state of that one server's deployment -- a classic "different servers disagree
about the current version" race. Category: race_condition_failover. Impact: about 45 minutes of
uncontrolled trading activity leading to a reported loss of roughly $460 million and a threat to
the firm's continued operation -- among the most severe automated-trading incidents publicly
documented, both in dollar terms and in how directly it traced to a single deployment error.
