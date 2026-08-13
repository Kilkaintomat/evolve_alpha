# Factor `526c8d38` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7def41d8`; explore=`55b2198c`; inspirations=`f70baf12`, `f724a3f5`

## Why this mutation
I have increased the signal decay window to 60 days to reduce turnover and stabilize the rank autocorrelation, while replacing the static FX multiplier with a rank-based regime filter to mitigate style crowding. These structural changes prioritize signal persistence and robustness against regime shifts, addressing the high-turnover and high-style-correlation identified in the lineage.

## Insights used
- [strategy_mutation] (beneficial) (high): Current signal turnover of 26.1 is high (fitness penalty 0.065). Factor autocorr is 0.989. Mutation: increase DECAYLINEAR windows from 15 to 45-60 to dampen unnecessary high-frequency noise and lower turnover costs.
- [strategy_mutation] (beneficial) (medium): FX trend conditioning (1.0 + fx_trend) is a weak linear multiplier. Correlation to style anchors (0.869) is high. Mutation: replace direct multiplier with a cross-sectional rank-based regime-switch filter for USDRUB.
- [threshold_tuning] (beneficial) (medium): Illiquidity factor (Amihud variant) uses 20d volume mean. Given the cross-section of 50, liquidity is crucial. Mutation: change volume-mean window to 60d to align with the 60-day liquid universe selection criteria.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by extending DECAYLINEAR windows from 15 to 60 days.** — This reduces high-frequency sensitivity and lowers the turnover penalty by forcing the signal to capture broader trends, directly addressing the high turnover and autocorrelation observed.
2. **Replaced the linear FX trend multiplier with a cross-sectional rank-based filter.** — Linear multipliers are prone to outlier sensitivity and style correlation; a rank-based regime filter normalizes the impact of the USDRUB trend across the cross-section, improving independence from style anchors.
3. **Aligned volume mean calculation window with liquidity universe criteria (60 days).** — Matching the signal's internal normalization window to the universe construction parameters ensures that 'abnormal volume' is measured relative to the correct baseline, increasing signal fidelity.

