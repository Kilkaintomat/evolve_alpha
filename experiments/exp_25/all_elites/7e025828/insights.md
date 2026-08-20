# Factor `7e025828` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9024d363`; explore=`7a2e97e7`; inspirations=`8a49ffde`, `cdcd9f3e`

## Why this mutation
The existing strategy suffers from high turnover costs despite good residual skill. By incorporating a volume-price correlation mechanism and replacing the brittle Brent trend with a more robust cross-sectional volume-liquidity metric, we Aim to reduce turnover while preserving alpha captured through VWAP pressure.

## Insights used
- [strategy_mutation][beneficial][high]
- [microstructure_mechanism][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated a volume-price correlation signal to validate institutional pressure, specifically using a 60-day window to harmonize with low-churn requirements.** — Volume-price correlation helps distinguish between liquidity-driven noise and genuine price pressure, improving signal quality and reducing the frequency of false reversals.
2. **Implemented a liquidity exhaustion filter by only weighting pressure signals when daily turnover significantly exceeds the 20-day rolling median.** — This thresholding prevents the model from trading in illiquid, high-spread names that bloat turnover costs and degrade the Martin ratio.

