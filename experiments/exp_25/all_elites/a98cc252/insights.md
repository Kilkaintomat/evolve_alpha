# Factor `a98cc252` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`174630f9`; explore=`8a49ffde`; inspirations=`77a86814`, `bc8dc20f`

## Why this mutation
The previous mechanism suffered from excessive signal noise and a weak correlation-based macro-tilt. By introducing an abnormal volume ratio and rank-based normalization, I have improved robustness and reduced the influence of extreme price/volume outliers, while tightening the regime-switching logic.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Integration of an abnormal volume ratio (volume / 60-day mean volume) to capture liquidity-driven accumulation/distribution signals.** — Abnormal volume is a well-documented microstructure indicator of sustained institutional activity. Replacing a simple turnover correlation with a volume-ratio anomaly addresses the insight that current signaling was too linear and noisy.
2. **Replaced simple FX trend (fx/shift - 1) with a cross-sectional RANK to reduce macro-tilt outlier sensitivity.** — Raw macro signals often contain extreme outliers that disrupt cross-sectional distributions. Ranking ensures the macro-tilt remains stable and does not overwhelm the security-specific signals, directly addressing the threshold-tuning insight.
3. **Increased the DECAYLINEAR window from 60 to 90 days for the price-volume correlation component.** — Expanding the decay horizon slows down factor turnover, addressing the high signal churn (34.5) observed in the lineage and aligning the mechanism with the desired low-churn regime.

