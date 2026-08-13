# Factor `3f116a6e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8c375afa`; explore=`b304dd98`; inspirations=`a5e18336`, `481f8e50`

## Why this mutation
Combined the robust flow-liquidity mechanism from the exploration parent with the beta-neutral residualization strategy. This hybrid approach aims to improve RankIC by capturing idiosyncratic microstructure signals while tempering churn with a decay-linear smoothing.

## Insights used
- strategy_mutation: Current mechanism (SLOPE_T of price) acts as a simple trend-follower.
- mechanism_shift: Incorporate overnight risk by using (open - close.shift(1)) gap behavior.
- strategy_mutation: The beta-neutral book (b2_net_pnl 0.539) is outperforming the raw selection_pnl, suggesting the factor benefits from residualization.

## Concrete changes from the parent
1. **Implemented an idiosyncratic flow-liquidity composite signal combining beta-residualized return-turnover correlation and Amihud illiquidity shocks.** — Residualizing returns removes market-wide noise, allowing the signal to focus on stock-specific alpha. Amihud shocks capture microstructure illiquidity, which provides a structural source of return that is less crowded than standard momentum.
2. **Integrated an overnight gap component as a cross-sectional feature to capture microstructure frictions.** — Overnight information flow is often distinct from intraday trends; by blending this with intraday price action, we capture inefficiencies that pure daily signals miss.
3. **Stabilized the output signal using a DECAYLINEAR filter and ZSCORE normalization.** — DECAYLINEAR dampens high-frequency noise and reduces turnover costs, while ZSCORE ensures the cross-sectional ranking is well-distributed for the beta-neutral book projection.

