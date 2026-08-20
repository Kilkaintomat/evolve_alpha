# Factor `999d1e2c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0675fa0f`; explore=`ad3e7366`; inspirations=`08b9a653`, `edb3723a`

## Why this mutation
I am combining the robust volume-price flow mechanics of Parent 2 with a more rigorous, rank-based normalization to address the high turnover identified as a harmful pattern in the lineage. By replacing the simple EMA(120) with a rank-based smoothing mechanism and incorporating a volatility-adjusted liquidity gate, I expect to improve signal stability while penalizing noisy high-frequency outliers.

## Insights used
- The signal has extremely high turnover (54.8) relative to its autocorrelation (0.958), indicating inefficient smoothing. Replace DECAYLINEAR(20) with a stronger decay or volatility-weighted decay to reduce costs.
- Current construction multiplies components directly. This introduces extreme outliers. Use SIGNEDPOWER or rank-based mapping before multiplication to ensure the composite signal doesn't over-rely on a single component's tail.
- The 'conviction' TS_CORR(ret, val, 20) is the most robust component. Shift the mechanism towards volume-price flow indicators like OBV or volume-weighted momentum to differentiate from standard price-only factors.

## Concrete changes from the parent
1. **Replaced direct component multiplication with a rank-based composite normalization; specifically, applied RANK() to each component before summation.** — Direct multiplication creates extreme outliers when one component dominates; ranking ensures each indicator contributes equally to the signal, reducing the influence of noisy tails and improving cross-sectional stability.
2. **Introduced a volatility-weighted volume-price flow indicator by scaling returns with abnormal volume; specifically, used (ret * (vol / TS_MEAN(vol, 60))).** — This acts as a liquidity-conviction gate, ensuring that price moves are only captured when validated by significant trading activity, which was a core strength of the lineage's successful 'conviction' components.
3. **Replaced long EMA smoothing windows with a rank-based decay; specifically, used RANK(EMA(signal, 60)) to reduce turnover.** — Aggressive EMA smoothing can induce lag, causing PnL decay. Using a rank-based decay preserves ordinal information while stripping out the absolute magnitude noise that forces churn, directly addressing the high signal turnover identified.

