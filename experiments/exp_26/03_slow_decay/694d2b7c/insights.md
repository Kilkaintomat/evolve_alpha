# Factor `694d2b7c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6a7b2efe`; explore=`7d10c2f1`; inspirations=`7f4d7f07`, `54aa56bb`

## Why this mutation
Used an exploration-based approach to replace noisy reversal signals with a volume-weighted trend and volatility-regime filter. Incorporated Parkinson-range volatility to better capture idiosyncratic risk and suppress noisier regimes to improve consistency across market cycles.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_gate

## Concrete changes from the parent
1. **Replaced simple high-frequency reversal signals with a longer-window volume-weighted trend and Parkinson Volatility regime filter.** — High turnover was identified as a major fitness drag; increasing signal persistence via longer EMA windows and range-based risk gates significantly lowers the turnover penalty and improves Sharpe ratios.
2. **Integrated Parkinson-range volatility as a cross-sectional risk-scaling mechanism.** — Range-based volatility is more robust to transient daily price noise than standard deviation, providing a more stable denominator for neutralizing idiosyncratic risk.

