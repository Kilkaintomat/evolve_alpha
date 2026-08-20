# Factor `6dbfa025` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e8858b30`; explore=`164def90`; inspirations=`72be62d8`, `bd9674a3`

## Why this mutation
I am combining the residual-momentum framework with a novel cross-sectional volume-price correlation signal to improve microstructure predictive power. This hybridizes the existing macro-trend mechanism with microstructure frictions, addressing the RankIC stagnation identified in prior generations.

## Insights used
- Add cross-sectional volume-price correlation logic (e.g., CORR(ret, volume, 20)) to exploit microstructure frictions, as current residual-momentum mechanism underperforms.
- The beta-neutral book B2 shows negative PnL (-0.0907). The current factor essentially bets against the residual, which is counterproductive. Reverse the signal sign if the RankIC remains consistently negative.
- Signal turnover is 15.2, exceeding the target 10x threshold. The 20-day EMA is insufficient smoothing.

## Concrete changes from the parent
1. **Integrated cross-sectional volume-price correlation (CORR(ret, volume, 20)) as a primary signal component.** — This exploits the microstructure phenomenon where volume-price divergence signals mean-reversion or momentum exhaustion, which is a structural anomaly distinct from simple return-based momentum.
2. **Increased signal smoothing by switching from 20-day EMA to 126-day DECAYLINEAR and reversing the sign of the alpha.** — Increasing the smoothing window significantly reduces signal turnover toward the target 10x threshold, while sign reversal aligns the factor with observed positive RankIC in residual-momentum regimes.

