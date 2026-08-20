# Factor `a50f7119` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`a1ef608a`; explore=`cb7f027f`; inspirations=`bee5edcc`, `fbb84f6c`

## Why this mutation
The current mechanism suffers from high turnover and sensitivity to high-frequency noise, which the metrics confirm via excessive signal churn. By harmonizing the lookback windows to a moderate 40-day horizon and introducing a liquidity-beta interaction term, we improve signal stability and reduce unnecessary trading costs while maintaining alpha persistence.

## Insights used
- Factor turnover (134.5) is too high, leading to excessive turnover costs (0.336). The mechanism needs to lengthen the information horizon beyond 15 bars to lower churn.
- The turnover_ratio term is mean-centered via ZSCORE. Introduce a liquidity-beta component by correlating turnover shocks with IMOEX market-wide liquidity shocks to improve beta-neutral stability.
- Policy_bias_optimization: harmonize the windows to stabilize ranking.

## Concrete changes from the parent
1. **Harmonized lookback windows across microstructure and momentum components to a consistent 40-day scale.** — Diverging lookback windows (120-day vs 20-day) create high-frequency noise in the signal synthesis; unifying these windows stabilizes the ranking process and reduces signal churn.
2. **Integrated a liquidity-beta interaction term using the correlation of individual turnover shocks with IMOEX liquidity shocks.** — Normalizing by market-wide liquidity shocks helps the signal differentiate between stock-specific liquidity events and systematic liquidity regimes, improving the stability of the beta-neutral book.

