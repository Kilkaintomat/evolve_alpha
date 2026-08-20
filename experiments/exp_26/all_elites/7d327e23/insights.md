# Factor `7d327e23` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`03562906`; inspirations=`17228ac6`, `080410b2`

## Why this mutation
I am introducing a multi-regime volatility dampener using a decay-weighted Parkinson estimator to improve MDD, and incorporating an Amihud-liquidity interaction with the intraday mean-reversion component to better manage the cost of price impact. These changes address the high autocorrelation and turnover issues while preserving the effective momentum and gap signals that drive the long-only book fitness.

## Insights used
- The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- The micro_reversion (close/vwap - 1) is a standard mean-reversion signal. Introduce an Amihud liquidity interaction term to weight this signal by how easily the price can be pushed away from VWAP.
- Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.

## Concrete changes from the parent
1. **Replaced simple rolling Parkinson volatility with a decay-weighted version to prioritize recent risk regime changes.** — Decay-weighting allows the volatility gate to adapt more rapidly to spikes in intraday risk, which protects the book from sudden high-volatility regimes and improves the overall MDD.
2. **Introduced an Amihud liquidity interaction term to the intraday microstructure reversion signal.** — Scaling mean-reversion by liquidity ensures that we only bet on price deviations that are likely to be corrected, rather than those driven by illiquid price gaps that may persist, improving the efficiency of the short-term signal.
3. **Reduced the final rank smoothing window from EMA(5) to EMA(3).** — Targeted reduction in smoothing helps to counteract the high autocorrelation (0.919) observed, injecting more signal freshness and reducing the lag in our ranking response.

