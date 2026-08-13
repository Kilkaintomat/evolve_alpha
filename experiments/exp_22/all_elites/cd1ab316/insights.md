# Factor `cd1ab316` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`457cf0db`; explore=`646e488d`; inspirations=`0d8f5832`, `5883c1be`

## Why this mutation
I combined the trend-conviction mechanism from the recent high-performing trend-following logic with a new intraday-overnight gap component to enhance alpha capture. The inclusion of a decay-weighted volatility filter rather than a simple mean improves robustness against microstructure noise, directly addressing the identified rigidities in the previous implementation.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor lacks intraday vs. overnight decomposition. Incorporate an (open/close) gap return term to capture overnight microstructure information, which is currently ignored.
- [mechanism_mutation][rigid][medium]: Parkinson range vol (h/l) uses a simple mean; this is style-correlated. Replace it with a decay-weighted volatility or Parkinson-based Z-score to better capture regime-specific noise.
- [strategy_mutation][beneficial][medium]: Current conviction signal (v/ema_v) is blunt. Replace with a cross-sectional rank of abnormal volume to better isolate institutional flows in a relative, rather than absolute, framework.

## Concrete changes from the parent
1. **Integrated an intraday-overnight gap return component to capture overnight microstructure anomalies.** — Adding (open - prev_close) / prev_close allows the model to differentiate between overnight news-driven shifts and intraday momentum, diversifying alpha sources as suggested.
2. **Replaced simple mean-based Parkinson volatility with an EMA-based decay-weighted version.** — Replacing a simple rolling mean with an EMA (window=20) provides a smoother, more responsive volatility denominator that adapts to recent regime changes, reducing noise without the rigidity of fixed window averages.
3. **Switched abnormal volume calculation from an absolute ratio to a cross-sectional rank.** — Using RANK(v / EMA(v, 60)) ensures the conviction signal is consistent across the cross-section, mitigating the impact of absolute volume differences between large-cap and small-cap names.

