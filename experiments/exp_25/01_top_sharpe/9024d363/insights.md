# Factor `9024d363` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96cf0863`; explore=`ff08e68d`; inspirations=`573354cd`, `a98cc252`

## Why this mutation
Stabilized the high-turnover microstructure signal by increasing the smoothing window and replacing the brittle liquidity gate with a more robust abnormality measure. Introduced market-trend conditioning to improve RankICIR by aligning microstructure reversals with the prevailing index momentum.

## Insights used
- [strategy_mutation][beneficial][high]: The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- [strategy_mutation][beneficial][high]: The RankICIR (0.012) is very low. Introduce a regime-switching bias by multiplying the signal by the sign of the 20-day moving average of IMOEX returns to align with the market trend.
- [strategy_mutation][beneficial][medium]: The liquidity gate uses TS_RANK(tv, 20). Replace this with a ZSCORE of abnormal volume (current volume vs 20-day mean) to better isolate liquidity shocks from baseline volume.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 60 to reduce signal high-frequency noise and lower transaction costs.** — High turnover (81.2) was penalizing the fitness score. Increasing the smoothing window aligns the signal decay with the liquidity-constrained execution environment, favoring longer-term microstructure persistence.
2. **Replaced TS_RANK(turnover, 20) with abnormal volume (turnover / TS_MEAN(turnover, 20)) and added a regime-conditioning factor using the sign of a 20-day IMOEX moving average.** — Abnormal volume is a more robust indicator of institutional liquidity shocks than simple rank. Multiplying by the market trend sign reduces the tendency to trade against persistent momentum, improving RankICIR.

