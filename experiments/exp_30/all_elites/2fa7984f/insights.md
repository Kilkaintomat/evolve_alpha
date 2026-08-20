# Factor `2fa7984f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`a9afc4a3`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
This mutation preserves the structural intraday/overnight decomposition while addressing high turnover and noise. By introducing volatility-normalized denominators and macro-contextual (USDRUB) filters, we strengthen the signal against noise and improve execution feasibility.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced simple intraday return denominator with a volatility-normalized ZSCORE(TS_STD) component.** — The original denominator (day_move.abs()) was prone to extreme values during low-volatility periods, causing signal noise. Normalization stabilizes the ranking, leading to more robust cross-sectional ordering and reduced turnover.
2. **Integrated a macro-tilt factor by interacting the overnight gap with the 60-bar USDRUB trend.** — Overnight gaps on the MOEX are frequently driven by FX shocks. Filtering the gap by the currency trend isolates firm-specific overnight sentiment from macro noise, increasing the signal's predictive edge.
3. **Increased the EMA smoothing window for the final factor from 20 to 60 bars.** — The high turnover (347.9) and raw autocorrelation indicate the signal is too reactive. A 60-bar EMA enforces longer-term persistence, reducing churn and lowering the turnover penalty, which directly improves fitness.

