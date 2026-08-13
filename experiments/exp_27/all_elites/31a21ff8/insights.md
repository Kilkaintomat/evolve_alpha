# Factor `31a21ff8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fe81bbda`; explore=`caa8e542`; inspirations=`0d26eac4`, `2e2bb80a`

## Why this mutation
The current mechanism suffers from high turnover and noise in the overnight gap signal, leading to poor signal decay. I am introducing a multi-scale volume-price interaction that uses both short-term (5-bar) and long-term (60-bar) liquidity-adjusted returns, and replacing the noisy overnight gap with an intraday-only momentum signal to improve signal persistence.

## Insights used
- turnover_regularization
- mechanism_reorientation
- information_horizon

## Concrete changes from the parent
1. **Replaced the noisy gap interaction with a multi-scale liquidity-adjusted momentum signal.** — The previous overnight gap signal was too sensitive to noise and had poor decay. By shifting to a volume-weighted long/short momentum profile (5 vs 60 days) adjusted by Amihud liquidity, we focus on structural trend continuation rather than overnight rebalancing noise, which should improve the information horizon and reduce turnover.
2. **Integrated a multi-scale temporal decay mechanism.** — Applying a dual-window smoothing approach (5-bar return momentum for short-term capture, 60-bar for trend baseline) allows the factor to balance short-term reaction with long-term persistence, directly addressing the low information horizon and high turnover issues.

