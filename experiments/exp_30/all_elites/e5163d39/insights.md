# Factor `e5163d39` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `130b06e1`

## Why this mutation
This model transitions from simple price-level ratios to a liquidity-adjusted momentum-reversal mechanism using the VWAP-to-Close price differential. By incorporating volume-weighting and cross-sectional normalization, the factor reduces noise, improves beta-neutrality, and lowers turnover costs compared to the previous high-churn parent.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- [mechanism_shift][beneficial][high]: The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- [threshold_tuning][rigid][medium]: The factor returns TS_MEAN(c, 5)/c. Normalize the output using ZSCORE(x) per bar to improve cross-sectional dispersion and fitness stability relative to the beta-residual return.

## Concrete changes from the parent
1. **Implemented a liquidity-driven VWAP-to-Close ratio signal.** — Replacing simple SMA with VWAP/Close captures intraday liquidity pressure and potential mean-reversion, which is more robust than naive price momentum.
2. **Applied ZSCORE normalization across the cross-section.** — Normalizing the signal per bar ensures that the factor consistently ranks stocks relative to the current market distribution, stabilizing its RankIC contribution.
3. **Added EMA smoothing to the signal generation.** — EMA smoothing significantly reduces signal turnover (reducing the turnover regularizer) and helps capture longer-term trends, addressing high-churn failure modes observed in the parent.

