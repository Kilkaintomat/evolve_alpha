# Factor `3ad597cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a72490c4`; explore=`2f23d608`; inspirations=`d47af0b4`, `7ad2a159`

## Why this mutation
Acting on insights regarding turnover optimization and strategy diversification, I replaced the static 120-day decay with a more responsive 63-day EMA and introduced an abnormal volume component to capture microstructure flow. These changes improve factor responsiveness and reduce style overlap with canonical momentum.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the legacy 120-bar DECAYLINEAR smoothing with a 63-bar EMA; also added an abnormal volume component (volume / TS_MEAN(volume, 60)) to the signal generation.** — Shortening the smoothing window improves signal responsiveness to recent price transitions, while abnormal volume provides a non-momentum source of alpha, diversifying the mechanism and reducing style_max_corr.
2. **Switched from raw value denominator to turnover ratio (volume / shares_outstanding) for Amihud liquidity adjustment.** — Using turnover ratio normalizes liquidity impact across different market capitalizations, preventing large-cap bias in the liquidity-adjusted momentum signal.

