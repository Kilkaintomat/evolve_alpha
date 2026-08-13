# Factor `219f99ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`913a75a7`; explore=`0df13fa1`; inspirations=`413b2e9d`, `c7d3116c`

## Why this mutation
The current mechanism suffers from high turnover and sensitivity to noise. By introducing a normalized liquidity filter (dynamic turnover ratio) and shifting from rank/mean-based signals to a ZSCORE-based institutional flow component, we aim to stabilize the ranking and improve the beta-neutral book's risk-adjusted performance.

## Insights used
- turnover_optimization (harmful)
- liquidity_gate (beneficial)
- model_structure (beneficial)

## Concrete changes from the parent
1. **Introduced a dynamic liquidity gate using the ratio of daily turnover to a 252-day moving average.** — Static liquidity gates (like median turnover) often fail during regime shifts. A dynamic ratio adapts to structural changes in market participation, ensuring that the ranking reflects relative liquidity quality rather than absolute volume.
2. **Replaced simple additive ranking with ZSCORE transformation of institutional flow and mean reversion signals.** — Additive rankings can compress the distribution and lose information about the magnitude of anomalies. ZSCORE preserves the relative strength of the signals, which is more effective for beta-neutral projection.
3. **Increased the smoothing window for the final signal to 60 days.** — Previous 20-day smoothing contributed to high signal turnover (28.4%). A 60-day window aligns better with the 126-bar fitness block duration, significantly reducing churn and turnover costs.

