# Factor `aca1bf4b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ab9b9cc9`; explore=`fb52ac52`; inspirations=`d0adbe5d`, `f013b837`

## Why this mutation
I am combining the liquidity-pressure mechanism from the high-performing Inspiration 1 with the intraday reversal logic of Parent 2, while incorporating a robust beta-neutralization step to address the RankIC collapse. This structure balances microstructure alpha capture with necessary risk-factor isolation.

## Insights used
- Factor autocorrelation is 0.999, indicating an extremely stagnant ranking.
- The current mechanism ignores the cost of trading relative to the liquidity of the underlying stock.
- The RankIC is near-zero (0.0017). The mechanism fails to capture residual alpha.

## Concrete changes from the parent
1. **Integrated an Amihud-inspired liquidity-cost multiplier to normalize raw reversal signals.** — Conditioning reversal strength on trading cost (abs_ret/value) ensures the signal prioritizes alpha that compensates for execution friction, preventing the model from chasing noise in illiquid names.
2. **Implemented trailing 250-bar REGBETA residualization on returns.** — Beta-neutralizing the underlying return series isolates idiosyncratic performance, which is essential given the parent's near-zero RankIC; this isolates alpha from market-beta drift.
3. **Standardized the DECAYLINEAR smoothing window to 60 bars.** — A 60-bar window provides a stable information horizon that balances signal persistence with turnover reduction, addressing the stagnation and high-churn issues observed in previous iterations.

