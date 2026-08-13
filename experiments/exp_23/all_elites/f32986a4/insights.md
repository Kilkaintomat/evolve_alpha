# Factor `f32986a4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`6605082b`; inspirations=`7db99463`, `69a9b5e1`

## Why this mutation
I am replacing the high-turnover, noisy linear momentum combination with a Corwin-Schultz microstructure friction metric to capture mean-reversion anomalies more reliably. By integrating a volatility-term structure filter and substituting the dampening liquidity-multiplier with a Boolean mask, I expect to improve signal persistence, lower turnover costs, and mitigate the intermittent drawdown issues observed in the lineage.

## Insights used
- strategy_mutation
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Replaced static VWAP divergence with Corwin-Schultz spread estimation as a proxy for microstructure friction.** — Corwin-Schultz provides a more theoretically robust measure of liquidity-driven mean reversion, which is expected to reduce the noise inherent in simple price-to-VWAP ratios.
2. **Replaced the continuous liquidity multiplier (RANK(val)) with a Boolean liquidity mask.** — Continuous multipliers often dampen valid signals in the mid-range of liquidity; a Boolean mask ensures full signal weight for liquid assets while abstaining on illiquid ones.
3. **Integrated a volatility-term structure filter using a ratio of short-term to long-term Parkinson volatility.** — Comparing short-term volatility to a long-term baseline helps identify regimes where mean reversion is more likely to be persistent, reducing the risk of deep drawdowns.

