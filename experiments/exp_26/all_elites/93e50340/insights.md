# Factor `93e50340` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a76e32d1`; explore=`5da6211e`; inspirations=`5b023ca6`, `908c3363`

## Why this mutation
The previous volatility-based factor suffered from style crowding and excessive turnover. I have shifted the mechanism to a price-volume interplay using abnormal volume and liquidity-adjusted momentum, which are less saturated in the archive and offer better style independence and robustness.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors (style_max_corr 0.866). Shift to price-volume interplay or liquidity shocks to achieve better style independence.
- [strategy_mutation][beneficial][medium]: Given the poor RankICIR (-0.051), consider incorporating Amihud illiquidity or volume-to-value ratios rather than just price volatility to exploit liquidity-risk premiums that are less saturated in the archive.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.975, indicating extremely slow turnover. While this minimizes trading costs, it limits capturing fast regime shifts. Introduce a faster-decaying component to improve RankICIR.

## Concrete changes from the parent
1. **Implemented a price-volume interaction mechanism using volume-weighted relative price drift.** — Moving away from raw volatility to volume-weighted signals captures liquidity-informed price pressure, which is more robust and less correlated with standard volatility factors.
2. **Integrated an abnormal volume component to prioritize signal importance during liquidity shocks.** — Normalizing returns by abnormal volume ensures the alpha signal is weighted by trading conviction, which helps in identifying structural regime shifts better than simple momentum.
3. **Increased smoothing using EMA spans to balance information persistence and turnover.** — By using a 40-bar EMA for the core signal, we maintain a lower turnover profile (improving costs) while still being more responsive than the previous 0.975 autocorrelation model.

