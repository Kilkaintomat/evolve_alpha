# Factor `c3d62c68` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `130b06e1`

## Why this mutation
I synthesized the momentum-based logic of Parent 1 with the liquidity-sensitive VWAP-to-Close mechanism inspired by Parent 2's insights, while applying beta-residualization to address the identified performance bottleneck. The new factor utilizes a multi-factor approach (VWAP-to-Close ratio smoothed by a 10-bar EMA) to improve information persistence and reduce the excessive turnover observed in the parents.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion
- performance_bottleneck

## Concrete changes from the parent
1. **Incorporated a VWAP-to-Close ratio mechanism to capture microstructure-driven reversal anomalies.** — Replacing pure price momentum with a liquidity-aware price-volume interaction (VWAP/Close) helps differentiate the alpha from crowded style anchors and exploits MOEX-specific intraday liquidity patterns.
2. **Applied beta-residualization to the factor output using rolling REGBETA estimation.** — The B2 metrics for both parents indicated high market sensitivity; by neutralizing the factor against IMOEX returns, we force the ranking to capture stock-specific skill rather than broad market beta.
3. **Introduced a 10-bar EMA to smooth the factor signal and reduce turnover regularizer impact.** — High autocorrelation and turnover in prior models indicated unstable rankings; smoothing the signal improves stability and reduces the transaction cost drag on long-only performance.

