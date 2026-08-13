# Factor `e7d831ab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`30e629cb`; inspirations=`3377434e`, `b4131e29`

## Why this mutation
This mutation preserves the robust microstructure-exhaustion component (VWAP pressure) while introducing a regime-aware macro-conditioning layer through Brent price trends. By replacing the simple 20-day momentum with a volatility-normalized, trend-filtered composite, the factor addresses both the style saturation and the high drawdown issues observed in previous iterations.

## Insights used
- strategy_mutation: Current mechanism is a simple 20-day momentum (c - shift(c, 20)). This is a saturated family with style_max_corr=0.893.
- mechanism_expansion: Add a term interacting the overnight gap with USDRUB or Brent price trends.
- performance_bottleneck: Introduce a trend-following overlay on the final composite to flatten entries and avoid holding through high MDD periods.

## Concrete changes from the parent
1. **Implemented a regime-aware alpha composite that interacts microstructure exhaustion (VWAP pressure) with Brent price-trend regimes.** — Microstructure signals are often regime-dependent; gating these signals by macro trends (Brent) reduces exposure to market-wide volatility spikes, improving the Martin ratio and drawdown management.
2. **Replaced simple momentum with a volatility-normalized reversal signal using Parkinson range estimates.** — Parkinson range normalization offers a more robust estimate of daily price volatility than standard returns, allowing for consistent signal scaling when market conditions shift.

