# Factor `1aa53ed4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
I am combining the structural framework of the GTJA-inspired momentum with a liquidity-conditioned microstructure signal to improve beta-neutral performance. By introducing volume-weighted price deviations and overnight gap information, the factor captures more alpha-specific dynamics while reducing the reliance on pure price momentum.

## Insights used
- [strategy_mutation][harmful][high]: The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- [mechanism_change][neutral][high]: Introduce overnight gaps (open/close) into the signal calculation.
- [strategy_mutation][harmful][high]: Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.

## Concrete changes from the parent
1. **Beta-neutralized price returns by subtracting trailing market beta.** — This corrects the high-beta bias of the original factor, improving the signal's ability to capture stock-specific alpha rather than market direction.
2. **Integrated overnight gaps and volume-weighted price deviations into a smoothed factor.** — Combining gap behavior with liquidity-weighted deviations captures microstructure anomalies while the EMA-based smoothing reduces signal turnover.

