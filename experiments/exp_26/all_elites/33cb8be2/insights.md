# Factor `33cb8be2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b5f76b2`; explore=`43ac2145`; inspirations=`2b706ae9`, `54aa56bb`

## Why this mutation
The parent program suffers from high turnover and sensitivity to noise. By replacing the static 21-day Amihud gate with a longer 90-day median and utilizing Parkinson range volatility for risk scaling, we create a more stable mechanism that filters noise while adapting to structural regime shifts. This preserves the core VWAP-pressure alpha while improving PnL consistency via lower turnover.

## Insights used
- turnover_optimization
- volatility_scaling
- liquidity_adaptation

## Concrete changes from the parent
1. **Extended the Amihud liquidity gate window from 21 days to 90 days.** — Short-term liquidity measures can be noisy and trigger unnecessary turnover during transitory volume spikes; 90 days provides a structural baseline for liquidity.
2. **Replaced ZSCORE/STD-based volatility scaling with Parkinson range volatility (high-low).** — Parkinson volatility captures intraday information which is more predictive of short-term price dynamics than daily close-to-close returns, improving risk-adjusted performance.
3. **Increased the DECAYLINEAR smoothing window to 90 days.** — Aligns the signal decay horizon with the structural liquidity measure to reduce signal churn and transaction costs, directly addressing the high turnover penalty.

