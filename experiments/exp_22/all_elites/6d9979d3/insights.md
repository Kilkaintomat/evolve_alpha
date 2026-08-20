# Factor `6d9979d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09e4f087`; explore=`fb0db57f`; inspirations=`92c58a5c`, `56272745`

## Why this mutation
I am introducing a dynamic volume-concentration feature and smoothing the macro-regime flip to address turnover penalties and inconsistent Martin ratios observed in the parent. By replacing the static weighting with a volume-aware regime-conditioned signal, I aim to improve both the information horizon and the stability of the long-only book.

## Insights used
- strategy_mutation
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Introduced 'Volume Concentration' (value / TS_MEAN(value, 20)) and smoothed USDRUB regime trend.** — Volume concentration identifies institutional flow intensity, while a smoother 60-day EMA on the USDRUB trend instead of a binary sign flip reduces signal volatility and turnover penalties.
2. **Implemented volatility-adjusted gap signal: (o / c.shift(1) - 1) / TS_STD(ret, 20).** — Normalizing the overnight gap by recent returns volatility prevents noisy, low-volatility gaps from dominating the cross-sectional rank, improving the consistency of the information signal.

