# Factor `cdcd9f3e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`180d647e`; inspirations=`c1e6987e`, `a1b6756c`

## Why this mutation
I am shifting the focus from high-churn macro-conditioned signals to robust microstructure anomalies. By replacing unstable multiplicative macro-tilts with cross-sectionally consistent rank-based components and normalizing gaps with price-range volatility, I expect to improve IC stability and reduce turnover costs.

## Insights used
- The macro-conditioning factor fx_corr causes sign instability by multiplying the entire rank-based alpha, leading to negative fitness.
- Introduce price-range volatility (High-Low) as a denominator for the gap signal to normalize for market noise, as the current gap signal is prone to outliers.
- Incorporate a liquidity-normalized Amihud proxy (abs(ret)/value) to filter against low-liquidity spikes that contaminate the alpha calculation.

## Concrete changes from the parent
1. **Replaced multiplicative macro-conditioning with rank-normalized additive components.** — Multiplicative factors often lead to regime-specific volatility and sign instability; converting to additive rank components ensures the final factor remains robust and consistent across the cross-section.
2. **Implemented volatility-normalized gap signal using daily High-Low range.** — Raw gaps are noisy; normalizing by trailing price range (volatility) filters out noise and ensures the signal captures genuine structural price gaps rather than intraday volatility spikes.
3. **Added an Amihud-based liquidity filter.** — Integrating an Amihud proxy (return amplitude over turnover) helps control for low-liquidity spikes that often contaminate microstructure signals, improving the overall signal-to-noise ratio.

