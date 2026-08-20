# Factor `e7e7aa8b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`aedaa0f4`; inspirations=`646b3b32`, `1959a666`

## Why this mutation
The current factor suffers from high signal volatility and weak cross-sectional IC due to its reliance on a simplistic up-day indicator. By switching to a volume-pressure mechanism (close/vwap) and incorporating a macro-regime filter derived from FX trends, we improve the signal's information horizon and align it with idiosyncratic performance, reducing turnover-driven penalties.

## Insights used
- [strategy_mutation] (harmful, high): The current factor... is a saturated momentum-reversal hybrid. Replace simple frequency count with volume-price interplay...
- [turnover_regularization] (fragile, medium): Factor autocorrelation... is too volatile... Use DECAYLINEAR(x, 20)... to smooth the signal...
- [mechanism_diversification] (beneficial, high): The factor relies on price direction only. Incorporate liquidity-sensitive metrics... to differentiate...

## Concrete changes from the parent
1. **Replaced simple price-trend frequency with a volume-weighted price pressure indicator (Close/VWAP - 1) smoothed via DECAYLINEAR(20).** — Simple frequency counts are prone to high churn and fail to capture liquidity structure. VWAP deviation provides a more robust indicator of price pressure relative to institutional volume, and linear decay smoothing significantly reduces signal autocorrelation.
2. **Introduced a regime-dependent macro filter using SIGN(USDRUB_trend) to condition the idiosyncratic signal.** — Integrating macro indicators like USDRUB volatility helps switch the factor's exposure based on currency regime, preventing the signal from firing in noise-heavy or regime-incompatible environments.

