# Factor `328562ea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b49ef61`; explore=`d7ee23e1`; inspirations=`bb9e9dde`, `1f41df17`

## Why this mutation
The refined factor integrates volume-based microstructure dynamics with volatility-scaled price positioning. By replacing the rigid tanh scaling with a dynamic Parkinson-volatility normalized component and reducing the smoothing window, the mechanism becomes more responsive to recent regime shifts, addressing the high turnover and drawdown issues seen in recent generations.

## Insights used
- turnover_optimization
- mechanism_expansion
- fitness_alignment

## Concrete changes from the parent
1. **Replaced static scaling with Parkinson volatility-based normalization; specifically divided raw signal by (MAX(high, 20)/MIN(low, 20))**2.** — Parkinson volatility provides a more robust intra-day noise estimate compared to static or return-based volatility, attenuating the signal during volatile regimes to improve the Martin ratio and reduce drawdowns.
2. **Reduced signal smoothing window; specifically changed from 40 to 12 in the DECAYLINEAR function.** — Shrinking the smoothing window directly reduces the signal's autocorrelation and turnover, addressing the high-churn failure mode identified in recent generations and improving fitness in the recent regime.
3. **Decoupled multiplicative interaction into weighted additive signals.** — Additive components reduce the sensitivity to noise in any single micro-component (like CS-spread), preventing the signal saturation observed in purely multiplicative structures.

