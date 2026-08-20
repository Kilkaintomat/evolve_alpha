# Factor `adf48652` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c1e6987e`; explore=`b5042fbc`; inspirations=`92876d1c`, `435ad55b`

## Why this mutation
Addressed low rank_ic and high signal turnover by replacing raw signals with ZSCORE-normalized components and introducing a decay-based smoothing mechanism. By decorrelating the liquidity friction proxy from regime volatility using explicit beta-residualization, the mechanism targets idiosyncratic liquidity shocks rather than market-wide variance.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is very high (82.9) compared to slow factors (<10). The raw_signal is too noisy due to raw_abn_vol. Incorporate DECAYLINEAR to smooth the abnormal volume component.
- [threshold_tuning][fragile][medium]: The liquidity proxy uses EMA(60), which is slow. The RankIC is near-zero (0.0059). Switch to shorter windows (e.g., 20) or use a non-linear scaling (e.g., SIGNEDPOWER) to boost sensitivity.
- [matrix_reinitialization][beneficial][medium]: The Parkinson volatility component is relatively stable, but the Amihud/Volume interaction (raw_signal) is dominated by outliers. Apply ZSCORE on the components before division to stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Normalized signal components using ZSCORE before interaction to prevent outlier dominance and stabilize cross-sectional ranking.** — Previous versions were dominated by extreme values in the Amihud/Volume ratio. ZSCORE mapping ensures each component contributes equally to the final signal, which is critical when combining heterogeneous metrics like liquidity friction and volume anomalies.
2. **Incorporated DECAYLINEAR smoothing on volume components and introduced explicit beta-residualized returns.** — High turnover (82.9) resulted from noisy raw signals. Decay-based smoothing (20-40 bar window) reduces churn, while beta-residualization isolates stock-specific liquidity drivers from market-wide moves, which improves the quality of the idiosyncratic signal.

