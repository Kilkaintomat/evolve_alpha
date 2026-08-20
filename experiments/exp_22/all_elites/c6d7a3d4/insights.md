# Factor `c6d7a3d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77c3943f`; explore=`ef755007`; inspirations=`98d0ab08`, `e4ffca24`

## Why this mutation
The current signal is overly slow (autocorr 0.967) and lacks performance consistency. I am introducing a faster, microstructure-aware component (overnight gap) and increasing reactivity by shortening smoothing windows to improve RankIC and capture missed regime shifts, while preserving the novel structure of the volatility-dispersion approach.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_diversification][beneficial][medium]
- [performance_bottleneck][fragile][high]

## Concrete changes from the parent
1. **Increased signal reactivity by reducing smoothing windows and introducing a short-term intraday reversal component.** — High autocorrelation indicates the signal is too sluggish to capture regime shifts; moving from 12-day to 5-day EMA and adding a gap-based reversal (open/yesterday_close) increases information capture.
2. **Introduced volatility-dispersion metrics via Parkinson range to replace simple price trends.** — Replacing static trends with structural risk-premia anomalies captures idiosyncratic volatility shifts which are more persistent and less noisy than simple price momentum.

