# Factor `42ec7de9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4acd96ac`; explore=`f537803a`; inspirations=`3549d991`, `26a44490`

## Why this mutation
I am introducing an overnight vs intraday decomposition and a liquidity-adjusted cross-sectional reversal factor to diversify away from the failing macro-tilt momentum. By replacing the brittle USDRUB correlation with microstructure-based signals, I aim to improve the predictive signal while maintaining stability through moderate EMA smoothing to keep turnover costs in check.

## Insights used
- structural_mutation
- mechanism_diversification
- turnover_optimization

## Concrete changes from the parent
1. **Introduced an overnight vs intraday signal decomposition: (open/close - 1) vs (close/open - 1).** — This exploits persistent gap behavior which is a distinct mechanism from daily price-volume trends, diversifying the factor's alpha sources.
2. **Implemented a liquidity-adjusted cross-sectional reversal factor using volume-weighted returns.** — Replacing macro-tilts with microstructure-driven reversal captures short-term mean-reversion dynamics, which are often more robust than regime-sensitive macro-correlations.
3. **Reduced EMA smoothing window from 20 to 10 days.** — Lowering the smoothing window addresses the sluggish response and high autocorrelation observed in previous versions, balanced against the need to keep annual turnover under control.

