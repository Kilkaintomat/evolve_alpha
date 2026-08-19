# Factor `8243a702` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`84457208`; explore=`66bb3c14`; inspirations=`b9e1567e`, `46c4199f`

## Why this mutation
I am addressing the harmful signal turnover and lack of predictive power by implementing a more stable, volatility-normalized, and liquidity-aware mechanism. By replacing the overly-sensitive short-term decay with a regime-aware, multi-factor approach, I expect to improve signal quality and long-term RankIC.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (610.1) is excessive, leading to a high turnover regularizer (1.525) that drags fitness below zero.
- [mechanism_design][beneficial][medium]: Overnight gaps often reflect volatility clusters. Incorporate an interaction with the trailing 252-bar volatility or a Parkinson range to filter out low-conviction gaps.
- [feature_engineering][fragile][medium]: Replace with a relative strength rank or volume-weighted momentum.

## Concrete changes from the parent
1. **Replaced short-term DECAYLINEAR(20) with a longer-term EMA(60) smoothing to reduce signal churn and stabilize ranking.** — High signal turnover was identified as a primary fitness drag. Using a longer EMA window provides a more stable, less jittery signal that is better suited for the 3bp commission environment.
2. **Implemented volatility-normalized overnight gaps using a 252-bar Parkinson range and a 120-bar rolling standard deviation.** — Overnight gaps are noisy indicators. Normalizing them by the long-term volatility structure prevents outlier dominance and ensures that the signal is meaningful relative to recent market conditions.
3. **Added an intraday liquidity exhaustion signal using the ratio of current-hour volume to the 60-day average volume.** — Institutional volume spikes often precede reversals. Incorporating intraday volume patterns helps identify liquidity exhaustion points, a mechanism underrepresented in the current lineage.

