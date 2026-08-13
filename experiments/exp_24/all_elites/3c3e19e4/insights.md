# Factor `3c3e19e4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`199b06df`; explore=`1b982cbd`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This mechanism combines abnormal volume analysis with price-volume correlation to capture microstructure friction while incorporating a decay-weighted volatility normalization to address poor drawdown management. By shifting away from raw range oscillators towards volume-based liquidity pressure, we aim to reduce style crowding and improve signal persistence.

## Insights used
- The factor has high style correlation (0.836) with canonical anchors. Mutation should move away from raw price-range oscillators toward volume-price interplay or macro-conditioned tilts to reduce style crowding and improve unique information content.
- The factor shows a Martin ratio of -1.945, indicating poor drawdown management. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to normalize signal intensity during high-volatility regimes.
- The mechanism relies on basic stochastic oscillator logic. Replace with a volume-conditioned reversal metric, such as using (1 - rank(volume)) * returns, to capture microstructure liquidity friction.

## Concrete changes from the parent
1. **Integrated abnormal volume defined as the ratio of volume to its rolling 60-day mean to capture liquidity pressure.** — Abnormal volume acts as a proxy for liquidity shocks, which often precede reversal in the MOEX environment, providing a more robust signal than raw price levels.
2. **Implemented volatility normalization by dividing returns by a 20-day rolling standard deviation of daily returns.** — Normalizing signal intensity by local volatility prevents the factor from over-allocating during high-volatility regimes, directly addressing the negative Martin ratio of the parent strategy.
3. **Shifted from a 9-day range oscillator to a 60-day volume-price correlation structure with EMA(30) smoothing.** — Expanding the window and introducing volume interactions reduces style crowding and lowers turnover, aligning with the goal of improving unique information and reducing execution costs.

