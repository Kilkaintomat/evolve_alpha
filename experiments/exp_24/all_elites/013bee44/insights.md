# Factor `013bee44` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ddacea3c`; explore=`92c429bc`; inspirations=`791e5f0d`, `f447400e`

## Why this mutation
The current signal suffers from excessive turnover (49.4) and poor beta-neutral performance. I introduced an EMA-based rank-autocorrelation constraint and transitioned the liquidity filter from an aggressive exponential scale to a linear one, which preserves cross-sectional diversity while curbing turnover.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover is excessive (signal_turnover_ann=49.4). The EMA(120) is insufficient to constrain churn. Agent should increase smoothing EMA or implement a rank-based autocorrelation constraint during signal synthesis.
- [threshold_tuning][rigid][medium]: The liquidity filter uses a fixed 5.0 exponent in an exponential rank. This is too aggressive for the 50-stock cross-section. Agent should test a linear scaling to maintain better cross-sectional diversity.

## Concrete changes from the parent
1. **Transitioned liquidity filter from exponential decay (exp(-5*rank)) to linear rank, providing a more balanced cross-sectional participation.** — Exponential scaling was overly concentrated on just the top liquid stocks; linear scaling retains more of the cross-section, reducing turnover-induced churn without losing the liquidity alpha.
2. **Increased signal smoothing from EMA(120) to EMA(250) and added an autocorrelation dampener to the synthetic raw signal.** — High turnover (54.2) significantly penalized the fitness; longer-term EMA coupled with autocorr dampening enforces a lower-churn signal that better handles MOEX liquidity constraints.

