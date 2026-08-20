# Factor `dec190de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbbe88a5`; explore=`a85a3af2`; inspirations=`01b29d01`, `c2c04350`

## Why this mutation
This model transitions from noisy, short-lived price-volume correlations to a robust microstructure-based signal. By incorporating overnight gaps and normalizing volume-based turnover by range volatility, we create a more stable and beta-neutral signal that aligns with the fitness function while reducing churn.

## Insights used
- The current IC decay horizon is 1.0, indicating the signal is too fast and suffers from high turnover (226.6). Shift toward slower mechanisms like multi-day price-volume trends to reduce turnover costs.
- Introduce price-volume interplay such as 'abnormal volume' (current volume vs 60-day mean) or 'VWAP pressure' (close / vwap - 1) to replace noisy rolling correlations that currently yield near-zero IC.
- Incorporate intraday range volatility (high/low) as a denominator. Volume-weighted returns during price drops can be noisy; normalizing by range vol improves signal quality.

## Concrete changes from the parent
1. **Implemented a multi-factor combination of overnight-return persistence and VWAP-relative pricing, normalized by intraday range volatility.** — Combining overnight gaps (information diffusion) with VWAP pressure provides a structural signal that is less prone to the noise of raw daily returns. Normalizing by range volatility ensures the factor adjusts for periods of instability.
2. **Lengthened rolling window analysis from 20 to 60 days for all TS operations.** — Increasing the window improves rank consistency and reduces turnover, directly addressing the high churn observed in the parent factor.

