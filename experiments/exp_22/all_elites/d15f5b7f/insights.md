# Factor `d15f5b7f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d54fa63`; explore=`05e6332a`; inspirations=`d7b8784c`, `b12ab16d`

## Why this mutation
I am introducing a volatility-normalized microstructure pressure signal combined with a regime-aware momentum filter to address the current signal's excessive churn and poor recency performance. By replacing the unconditioned rank differential with a volatility-weighted, smoothed momentum-reversal hybrid, I expect to lower turnover regularizer costs while maintaining the high RankIC t-stats observed in recent generations.

## Insights used
- [strategy_mutation][high]: High signal turnover (204.5) significantly penalizes fitness. The current factor has low autocorrelation (0.446), indicating excessive churning. Increase the smoothing of raw_signal using EMA to reduce turnover and transaction costs.
- [indicator_refinement][high]: The negative Martin ratio (-3.171) indicates inconsistent performance across time. The factor relies on simple rank differences; incorporate a regime-dependent filter, such as RUONIA or USDRUB trends, to condition entries.

## Concrete changes from the parent
1. **Introduced a regime-conditioned momentum-reversal hybrid signal stabilized by EMA smoothing.** — High annual turnover (204.5) was drastically hurting fitness. By applying a 10-day EMA to the final raw signal and incorporating a USDRUB-trend regime filter, I reduce the signal noise that causes excessive trading, while conditioning entries on macro-stability improves recency-weighted Martin ratios.
2. **Replaced simple rank-based pressure with volatility-normalized microstructure deviations.** — The previous pressure signal (C/VWAP) was too noisy. Using a volatility-scaled deviation from internal price range benchmarks stabilizes the cross-section, which historically improves ICIR and reduces drawdown depth.

