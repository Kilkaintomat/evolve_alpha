# Factor `3a33b484` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a76e32d1`; explore=`d72c9034`; inspirations=`5b023ca6`, `07a3beba`

## Why this mutation
The existing volatility-based mechanism (TS_STD/close) is style-crowded. I am shifting to a hybrid alpha structure that blends idiosyncratic residual momentum with volume-based liquidity shocks (abnormal volume) and overnight gap returns to achieve stylistic independence and improved alpha persistence.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors (style_max_corr 0.866). Shift to price-volume interplay or liquidity shocks to achieve better style independence.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.975, indicating extremely slow turnover. While this minimizes trading costs, it limits capturing fast regime shifts. Introduce a faster-decaying component to improve RankICIR.
- [strategy_mutation][beneficial][medium]: Given the poor RankICIR (-0.051), consider incorporating Amihud illiquidity or volume-to-value ratios rather than just price volatility to exploit liquidity-risk premiums that are less saturated in the archive.

## Concrete changes from the parent
1. **Transitioned from a single-variable volatility signal to a multi-factor blend of residual momentum, overnight gaps, and abnormal volume.** — By moving away from a simple volatility proxy, we reduce style correlation. The multi-factor approach incorporates microstructure and liquidity information, which are less saturated in the current archive.
2. **Introduced a liquidity-conditioning term using abnormal volume (volume relative to its 60-day EMA).** — Abnormal volume serves as a high-frequency indicator of conviction, helping to weight the momentum component towards periods of higher market participation and improving predictive power.
3. **Added a dual-window smoothing mechanism combining EMA and shorter-term decay to allow for quicker regime responsiveness.** — The previous signal was too slow (autocorr 0.975); blending in a faster component allows the signal to react to microstructure shifts more quickly while maintaining overall robustness.

