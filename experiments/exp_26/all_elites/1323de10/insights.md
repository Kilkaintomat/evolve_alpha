# Factor `1323de10` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`217c065a`; explore=`c2a0bf52`; inspirations=`acc95a17`, `778a8125`

## Why this mutation
I am introducing a short-term reversal component (1-5 day return) to combat the high factor_autocorr_raw (0.938) and improve recency, while simultaneously applying SCALE after ZSCORE to balance component contributions. This rebalancing and the addition of a high-frequency signal addresses the lack of responsiveness observed in the explore-focused parent.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.938) and low signal_turnover indicate an overly static signal. Mutation should introduce higher-frequency components like a short-term reversal (1-5 day return) component to improve recency.
- matrix_reinitialization: The ZSCORE blending assumes equal distribution of components, but trend dominates variance. Use SCALE after ZSCORE to ensure all four components have equal impact on the final raw_signal.
- strategy_mutation: The trend component uses DECAYLINEAR(40). Since rank_icir_recency is negative (-0.168), the current momentum decay is too slow. Shift toward a faster 20-day decay to improve recent performance.

## Concrete changes from the parent
1. **Integrated a 5-day short-term reversal component to introduce high-frequency responsiveness; specifically replaced the slow 40-day DECAYLINEAR momentum trend with a faster 20-day trend and added a 5-day return reversal factor.** — The current signal is too static (autocorr 0.938). Adding a reversal component increases signal turnover and responsiveness to immediate price moves, which is vital for improving negative rank_icir_recency.
2. **Implemented SCALE normalization after ZSCORE for all alpha components to ensure equal contribution; specifically applied SCALE to trend, overnight, intraday, and reversal sub-components.** — ZSCORE preserves outliers but does not equate signal magnitude. SCALE ensures that high-variance components (like trend) do not overwhelm lower-variance alpha sources, leading to a more balanced and robust signal synthesis.

