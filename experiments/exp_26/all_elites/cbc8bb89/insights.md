# Factor `cbc8bb89` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1e3ce01`; explore=`645f2a14`; inspirations=`db959d79`, `5c43acdd`

## Why this mutation
The current signal is too slow (factor_autocorr_raw=0.951) and lacks responsiveness, leading to poor recent performance consistency. By replacing the static DECAYLINEAR(60) window with an adaptive EMA(20) and incorporating an overnight-gap vs. intraday drift component, we improve signal responsiveness and better capture liquidity regimes as suggested by insights.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses market_ret.shift(1) interaction, but IC decay horizon remains high (40). Introduce lead-lag cross-sectional ranking against lagged market-wide Amihud shocks to better capture liquidity-driven return regimes.
- [threshold_tuning][rigid][medium]: Rank autocorrelation is 0.951, implying very slow signals. Current signal_turnover_ann is 41.4, which is suboptimal. Reduce DECAYLINEAR window from 60 to 20-30 to increase signal responsiveness and IC decay.
- [strategy_mutation][beneficial][medium]: The factor ignores overnight gaps. Incorporate the log-return difference between (open/close.shift(1)) and (close/open) to capture overnight vs intraday price behavior.

## Concrete changes from the parent
1. **Replaced static 60-day DECAYLINEAR window with a 20-day EMA to increase signal responsiveness and reduce autocorrelation.** — High autocorrelation (0.951) indicates the signal is too slow for the current market regime; reducing the memory window improves information decay and reduces lag.
2. **Incorporated an overnight-intraday decomposition component using (open / close.shift(1)) - 1 and (close / open) - 1.** — Separating overnight gap behavior from intraday drift provides more granular microstructure detail, as suggested by the lack of gap information in the parent.
3. **Implemented cross-sectional RANK normalization for final factor output after combining non-linear signal components.** — RANK ensures that the signal maintains cross-sectional stability, which is critical for the beta-neutral book projection to work correctly, preventing outliers from dominating the weight allocation.

