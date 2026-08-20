# Factor `9554349e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88a25a35`; explore=`64c94fd4`; inspirations=`3d70a220`, `dc22626e`

## Why this mutation
This model integrates beta-residualization to focus on idiosyncratic signals and introduces volume-price interplay (VWAP vs Close) to capture liquidity-based pressure. By utilizing decay-smoothed intraday components alongside overnight gaps, we drastically reduce signal turnover while maintaining the high RankIC potential of the underlying microstructure anomalies.

## Insights used
- strategy_mutation: High turnover (1760.3) destroys fitness via the 0.0025 penalty. The 6-bar mean ratio is too noisy. Switch to a lower-frequency mechanism or smooth the signal with a longer decay.
- strategy_mutation: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- new_mechanism: Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.

## Concrete changes from the parent
1. **Implemented beta-residualization for all returns to isolate idiosyncratic alpha.** — By subtracting beta * market_return, we ensure the factor aligns with the fitness metric (beta-residual return), reducing market-correlated noise.
2. **Integrated liquidity-adjusted VWAP pressure and overnight gap reversion as primary signal components.** — Combining VWAP divergence and overnight gap reversion captures microstructure inefficiencies that are more stable than raw price means.
3. **Applied DECAYLINEAR(40) to smooth signals and mitigate high turnover.** — Smoothing reduces signal noise and trading churn, which is critical for lowering the turnover penalty in the fitness calculation.

