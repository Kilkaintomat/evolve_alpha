# Factor `1a0d4366` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`329ccc1c`; explore=`2011a830`; inspirations=`24e7aa19`, `ad4f8ad9`

## Why this mutation
The current mechanism suffers from high style correlation and excessive turnover, suggesting it is stuck in a local optimum of 'momentum-lite' signals. I have replaced the redundant price-divergence components with a macro-conditioned microstructure signal using USDRUB trend sensitivity and volume-weighted price pressure to improve alpha independence while reducing churn.

## Insights used
- [strategy_mutation][harmful][high]: High style_max_corr (0.917) indicates style cloning.
- [policy_bias_optimization][harmful][high]: The negative b2_net_pnl (-0.0405) suggests the current factor lacks predictive power on beta-neutral residuals.
- [strategy_mutation][beneficial][medium]: The 'pressure' signal (c - mid) / (h - lo) is a common microstructure pattern. To differentiate, incorporate a volume-weighted pressure component using vwap / close.

## Concrete changes from the parent
1. **Replaced the redundant residual/pressure/gap blend with a macro-conditioned volume-price divergence signal.** — The previous combination was highly correlated with standard momentum/reversion styles. By using volume-weighted price divergence (VWAP/Close) and a USDRUB-trend macro factor, we introduce structural, non-style-cloned information that is more robust to regime shifts.
2. **Reduced EMA smoothing window to 30 and introduced a Corwin-Schultz-inspired liquidity filter.** — Reducing the EMA window from 60 allows the signal to react more nimbly to regime changes. Replacing the canonical Amihud filter with a more granular microstructure-based liquidity proxy helps lower style correlation and improves alpha-beta separation.

