# Factor `25e417e8` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`48c1b8c5`; explore=`ce4d1e5a`; inspirations=`67fb8e92`, `5057e72c`

## Why this mutation
The previous TS_RANK approach was a high-correlation style clone. By replacing it with a multi-factor interaction model that combines liquidity-adjusted volume shocks (Amihud proxy) and macro-conditioned regime shifts (USDRUB trend), we move away from saturated momentum niches while addressing the high turnover and drawdown issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [optimization_pattern][fragile][medium]

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned volume shock mechanism to replace simple price ranking.** — By using value/volume ratios adjusted by historical turnover (Amihud-style proxy), the model now prioritizes names with institutional information flow rather than just price movement, which helps reduce style correlation.
2. **Introduced macro-regime scaling using USDRUB trend filters.** — Multiplying the cross-sectional signals by the sign of the recent USDRUB trend (100-bar window) allows the alpha to flip sign or dampen exposure depending on the currency regime, improving Martin ratio consistency across blocks.
3. **Added DECAYLINEAR(60) smoothing to the final alpha signal.** — Increasing the smoothing window directly addresses the high turnover regularizer (0.253), aiming to push factor_autocorr_raw above 0.9 and stabilize the long-only book.

