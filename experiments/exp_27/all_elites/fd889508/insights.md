# Factor `fd889508` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a85a3af2`; explore=`83f2c47e`; inspirations=`01b29d01`, `50419b31`

## Why this mutation
This mutation replaces the saturated volume-only signal with a macro-conditional price-volume interaction mechanism. By conditioning volume-weighted price reversals on the trend of USDRUB (a key macro factor for MOEX), we capture regime-dependent microstructure frictions and improve alpha stability while reducing turnover via EMA smoothing.

## Insights used
- The current factor is a clone (style_max_corr=0.995). The mechanism (volume-weighted return during price declines) is highly correlated with standard reversals. Replace with a non-canonical mechanism like liquidity-beta or macro-tilt interactions.
- Introduce overnight returns (open/close) into the calculation. Current usage of daily close relies on overlapping information; separating the gap captures distinct microstructure information.
- Factor uses absolute returns divided by volume. Try using residualized returns (ret - beta * market_ret) to align with the fitness objective of beta-neutral book performance.

## Concrete changes from the parent
1. **Implemented macro-regime conditioned signal by multiplying volume-weighted microstructure indicators by the trend of USDRUB.** — Conditioning factors on macro variables helps identify regimes where liquidity constraints are more likely to cause mispricing, improving IC consistency.
2. **Replaced simple volume-based reversals with a combination of overnight gaps and beta-residualized returns normalized by intraday range.** — Residualized returns ensure the signal aligns with the goal of beta-neutral performance, while normalization by range volatility helps filter out noise during high-volatility regimes.
3. **Added EMA smoothing to the final alpha signal to manage turnover and improve persistence.** — Smoothing the signal reduces extreme daily churn, directly addressing the turnover regularizer penalty that significantly impacted the parent factor's fitness.

