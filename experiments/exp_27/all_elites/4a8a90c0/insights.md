# Factor `4a8a90c0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01ae5e4a`; explore=`9f82eab4`; inspirations=`f6836517`, `6914f749`

## Why this mutation
The signal turnover is currently excessive (47.3), leading to a high regularizer penalty. I am introducing a decay-weighted liquidity gate to better prioritize genuine volume and replacing the 20-day EMA trend with a 3-day momentum shift to improve responsiveness at shorter horizons.

## Insights used
- [turnover_optimization]
- [parameter_tuning]
- [mechanism_design]

## Concrete changes from the parent
1. **Replaced rolling mean-based liquidity gate with a DECAYLINEAR(20) weighted mean for the Amihud proxy to prioritize recent liquidity shocks.** — Decay-weighted windows capture recent shifts in liquidity more effectively than simple rolling means, allowing the model to adapt to changing volatility regimes faster.
2. **Replaced the 20-day EMA trend conviction with a 3-day momentum shift (c / c.shift(3) - 1).** — Shorter-term momentum better aligns with the intraday gap reversion signal, reducing the lag in the conviction mechanism.
3. **Introduced a cross-sectional ZSCORE to the Parkinson-volatility scalar.** — Normalizing the volatility scalar cross-sectionally ensures that the risk-gating mechanism is consistent across stocks with varying natural volatility levels.

