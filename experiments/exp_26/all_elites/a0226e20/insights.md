# Factor `a0226e20` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da23dc52`; explore=`014342e3`; inspirations=`41b2adb7`, `92d5fa2c`

## Why this mutation
This model integrates an overnight microstructure gap signal with a volume-weighted trend momentum (VW-trend) approach, ensuring style diversity by avoiding pure price-based trend components. It uses a regime-gated volatility filter to mitigate high-volatility noise and improve Sharpe stability.

## Insights used
- The alpha ignores intraday momentum. Incorporating intraday return (close/open - 1) alongside the overnight gap can enrich the information set without increasing turnover.
- The current signal uses raw overnight gaps. Combining this with volume-weighted turnover (turnover ratio/VWAP difference) creates a more robust microstructure signal less prone to noise.

## Concrete changes from the parent
1. **Integrated an overnight gap signal with an intraday momentum component and volume-weighted return.** — Combining overnight sentiment (gap) with session-long drift (intraday momentum) provides a more holistic view of microstructure inefficiencies, while volume-weighted returns stabilize the signal against spurious price movements.
2. **Implemented a volatility regime gate using market return standard deviation to dampen signals.** — Scaling by relative market volatility helps prevent signal blow-up in high-volatility regimes, protecting the strategy from excessive drawdowns and improving sortino/sharpe ratios.

