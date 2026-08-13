# Factor `cbe88265` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a85a3af2`; explore=`fbbe88a5`; inspirations=`01b29d01`, `c2d51213`

## Why this mutation
The new factor combines a cross-sectional price-volume interplay (VWAP pressure) with a liquidity-adjusted trend mechanism, departing from the high-churn correlation patterns of the parents. By incorporating residualized returns and smoothing via DECAYLINEAR, the mechanism aligns with the beta-neutral fitness goal while mitigating the turnover penalty that plagued previous iterations.

## Insights used
- The current factor is a clone (style_max_corr=0.995). The mechanism (volume-weighted return during price declines) is highly correlated with standard reversals. Replace with a non-canonical mechanism like liquidity-beta or macro-tilt interactions.
- Introduce price-volume interplay such as 'abnormal volume' (current volume vs 60-day mean) or 'VWAP pressure' (close / vwap - 1) to replace noisy rolling correlations that currently yield near-zero IC.
- Signal turnover is 226.6, causing a 0.567 penalty. Use EMA or DECAYLINEAR for smoothing inputs to enforce a lower rank automorphism and improve fitness.

## Concrete changes from the parent
1. **Implemented a VWAP pressure factor (close / vwap - 1) smoothed by DECAYLINEAR to replace high-churn correlation components.** — VWAP pressure captures mean reversion relative to intraday liquidity, while the linear decay smoothing produces a more stable signal that resists turnover-induced fitness penalties.
2. **Residualized the return component by subtracting the product of beta and market returns before calculating cross-sectional signals.** — Aligning the input data with the beta-neutral book's structure directly addresses the instruction to provide specific skill rather than market-driven exposure.

